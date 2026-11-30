# AeroBeat Generative Map Service - architecture plan

Status: all blocking questions answered 2026-11-28; ready for approval. No repo created, no
infrastructure provisioned.
Date: 2026-11-28
Supersedes: the sketch in `2026-10-25-bsgen-aerobeat-integration.md` section "bsgen 1.5.3 + GPU benchmark"
relating to service design. Generation findings there remain authoritative.

## Goal

Let an AeroBeat athlete request any song and get playable AeroBeat charts without waiting on a
human mapper. Songs already generated are served instantly from cache; a song seen for the first
time is generated on demand. The system builds a durable database of converted charts as a
byproduct of normal use.

## Decisions already made by Derrick

These are settled. Do not relitigate them in review.

1. **bsgen is a go.** Current upstream quality is within striking range. Difficulty is not
   perfect but is not being corrected with a calibration layer. The answer to drift is staying
   current with upstream versions.
2. **Per-map cache identity.** BeatSaver map ID is the unit, not the song's audio. Two mappers
   covering the same song produce two different charts.
3. **Any authenticated athlete can trigger a cold generation.**
4. **Guests play cached songs only.** No account, no cold generation. Zero marginal compute.
5. **Identity is separate from this service.** An AeroBeat account system owns signup and tiers.
   This service consumes its trust model. It does not own accounts.
6. **Vendors are never tied to a polyrepo.** Product repos generalize behaviour behind a seam;
   a vendor repo supplies the concrete provider. Neither repo may hard-code AWS.
7. **Build the AWS seam up front, not as a later refactor.** The seam is designed and used from
   the first implementation stage. This overrides an earlier draft's "extract the seam at stage 5"
   sequencing; stage 5 is removed as a result.
8. **Multi-version cache.** Hold several bsgen versions server-side, each with its own corpus;
   clients may request a specific version or default to latest. A cache bust is a deliberate call
   made when a release justifies it, not an automatic consequence of upgrading.
9. **Accept upstream drift.** Staying current with bsgen is the chosen answer to difficulty
   quality. Do not build a calibration layer.
10. **Generate both Flow and Boxing.** Flow is near-complete; Boxing is earlier and will absorb
    most of the ongoing iteration. The service stores both.
11. **No audio stored in the corpus.** Workers fetch audio per job, use it, discard it. Charts are
    the durable product. See the provider section.

## Non-goals

- Audio redistribution. Workers fetch audio per job, use it, discard it; charts are the durable
  product and the payload the service stores and serves (decision 11).
- A difficulty calibration layer. See decision 1.
- Multi-region, multi-cloud, or vendor portability as a live requirement. Vendors are swappable
  by design, not simultaneously deployed.
- Chart authoring, editing, or manual correction tooling.
- Recommendations, search ranking, or social features.

## Vocabulary

- **Chart** - one generated AeroBeat gameplay difficulty (Flow or Boxing). The product.
- **Ladder** - the set of difficulties generated for one map in one run.
- **Map** - a provider's Beat Saber map. Identified by provider plus provider ID.
- **Recipe** - the complete set of generation parameters. Its hash decides cache identity.
- **Cold** - a map with no generated artifact for the active recipe.
- **Warm** - a map whose artifact exists and can be served without generating.

## Architecture: two polyrepos now, more only if earned

The vendor rule drives this. Ownership splits along "what is AeroBeat's" versus "who implements it."

| Repo | Owns | May import AWS |
|---|---|---|
| `aerobeat-account` | Signup, login, SSO, email verification, tier assignment, token issuance. **Deferred until it exists** - see below. | No - via vendor |
| `aerobeat-bsgen-service` | Cache, queue, admission policy, generation orchestration, chart delivery | No - via vendor |
| `aerobeat-vendor-aws` | Concrete AWS bindings for the above seams | Yes |

Both product repos depend on narrow interfaces they define themselves. The AWS vendor repo
implements those interfaces. Swapping to another host later means writing a second vendor repo
and changing one composition line - not touching product source.

This mirrors the existing pattern: `aerobeat-vendor-modio` sits behind `aerobeat-tool-api`, and
`aerobeat-web-vendor-beatsaver` sits behind `aerobeat-web-content-authoring`.

### Repos this plan proposes

**Now:**

- `aerobeat-bsgen-service` - new. Product logic, seam-defined, no AWS.
- `aerobeat-vendor-aws` - new. Both AWS adapters as separate packages inside one repo.

**Later, only when the account system actually exists:**

- `aerobeat-account` - identity. Defer entirely; see open question 5.
- A split of the account adapter out of `aerobeat-vendor-aws`, if and when it earns it.

Why two repos rather than four now. An earlier draft proposed four, justified by "the account
seam and the generation seam have different lifecycles and different consumers." That reasoning
does not survive scrutiny: the account seam is one function returning four fields, which does
not have a lifecycle, and there is no account system to consume it. Four repos for one
implementation with no second consumer and no portability requirement in play is coordination
tax - CI, version pins, cross-repo changes - for no observed benefit. AWS is a first-party SDK
with no upstream release cadence to track, unlike `aerobeat-vendor-modio`, which earned its own
repo by having an independent vendor.

The one genuine reason to separate later is credentials: the account adapter handles session and
password material, the generation adapter handles object-store and GPU credentials. Different
blast radius. That is a reason to wait and split at the credential boundary, not a reason to
create two empty repos today.

## Providers (decided 2026-11-28)

One provider interface, three implementations, with materially different risk and quota profiles.

| Provider | Identity | Audio source | Storage | Quota weight |
|---|---|---|---|---|
| BeatSaver | map key | provider API, fetched per job | charts only | Normal |
| YouTube | video ID | athlete-side extraction, else yt-dlp | charts only | Normal |
| Upload | audio hash + metadata | supplied by athlete | charts only | Normal for single, high for batch |

Key properties shared by all three:

- Audio is **transient working state**, never a durable corpus entry.
- Cache identity is the provider's own identifier, never a similarity heuristic. A miss is a miss.
- Playlist support exists for BeatSaver and YouTube, and is **paid-tier only** because it consumes
  athlete quota far faster.

### Provider interface

```
resolve(ref) -> SongMetadata              # durable id, title, artist, bpm if known
audio(ref, sink) -> AudioHandle           # transient; caller must not retain
fingerprint(handle) -> audio_sha256
```

Retry, hashing, transcoding and caching stay in the pipeline, not in providers. A provider that
needs special retry semantics is a signal the retry layer is wrong.

### The yt-dlp maintenance burden is a standing cost, not a one-time one

yt-dlp is a moving target by design - the extraction path breaks whenever YouTube changes. This is
accepted, but it means YouTube support carries an ongoing maintenance obligation that BeatSaver
does not. Preferring athlete-side extraction where possible is partly about risk and partly about
keeping that obligation smaller.

## The seams

Each product repo declares its own interface. This is the contract; vendor repos implement it.

### Account seam (consumed by the service)

The service needs exactly two things from identity:

```
resolvePrincipal(token) -> { subject, tier, verified, createdAt } | InvalidToken
```

That is the whole dependency. The service does not sign up users, store passwords, or know
which SSO provider was used. `tier` is an opaque string the service maps to an admission policy.

Keeping this to one call is what makes identity genuinely replaceable. If the service needed
more, it would start to own identity by accident.

### Storage and compute seam (consumed by the service)

The service's infrastructure needs, stated provider-neutrally:

- **BlobStore** - put, get, exists, signedReadUrl(key, ttl)
- **Index** - a durable keyed record store with unique-constraint support
- **Queue** - enqueue, lease, acknowledge, deadLetter
- **WorkerPool** - request N workers with a given image and resource class, report completion
- **TokenVerifier** - the account seam above

Everything else - cache semantics, admission, retries, recipe identity, version selection - is
product logic and belongs in `aerobeat-bsgen-service`, not in a vendor repo.

**Two implementations from the start (decision 7).** The AWS adapter is written first, but a local
implementation of the same interfaces ships alongside it: filesystem blobs, SQLite index and
queue, subprocess worker. The local one is the contract test the AWS adapter must satisfy, and it
gives a laptop mode that iterates in seconds instead of provisioning a stack. Cheap, and it makes
the seam real because there are two implementations of it rather than one and an aspiration.

**The seam is deliberately not an HTTP contract.** It is an in-process interface. Identity in
particular may end up as a library call or a locally-verified JWT rather than a remote service,
and designing around RPC latency would foreclose that for no reason.

## Cache identity

The highest-consequence decision. Getting it wrong means either serving stale charts or
regenerating needlessly.

```
ArtifactKey = (provider, provider_map_id, recipe_fingerprint)
InputDigest = sha256(provider archive bytes)   # stored WITH the artifact, not in the key
```

`provider_map_id` is BeatSaver's map key, and it is what makes per-map identity work: two
mappers covering one song have different keys and therefore different charts.

**Correction (from adversarial review, verified).** An earlier draft called the map key "stable,
never reused" and treated the archive digest as diagnostic only. That is wrong. BeatSaver map
keys are stable as *identifiers*, but the *archive behind a key can change* - mappers re-upload,
re-zip, swap audio, fix a chart. A key that pins identity is correct for "whose chart is this?"
and insufficient for "which bytes did the model see?". Those are two axes and both matter:

- **Per-map key** answers ownership. Settled by Derrick. Unchanged.
- **Input digest** answers reproducibility.

The rule: on a warm hit, compare the provider's current archive digest against the stored
`InputDigest`. If they differ the entry is `stale_input`, not `ready`. Configuration chooses
whether to serve the stale artifact (defensible - it is still a valid chart for a song the
athlete asked for) or regenerate. What must never happen is serving it as if nothing changed.
This was going to be a silent, unbounded defect: no error, no log, just charts generated from
bytes that no longer exist, discoverable only by someone re-hashing an archive by hand.

Deliberately **not** in the key:
- Song title, artist, BPM, cover, tags. These are descriptive metadata and change freely.
- Audio hash. This is a diagnostic field, not identity. See below.

### Why audio hash is not the key

An earlier draft proposed keying on audio hash so identical audio would dedupe. That is wrong
for this product. BeatSaver frequently carries several maps for one song, and those maps have
different note layouts. Keying on audio would serve mapper A's chart to a request for mapper B's
map. Derrick's per-map decision settles this: identity is the map.

Audio hash is still stored, for three real uses: detecting an archive that changed underneath a
map ID, debugging "why did this regenerate", and de-duplicating *storage* of audio bytes.

### Recipe fingerprint

A hash over everything that determines output bytes:

```
{
  generator: {
    bsgen_version,      # "1.5.3"
    bsgen_commit,       # tags move; commits do not
    worker_image,       # digest, not tag
    compute_class,      # "gpu" | "cpu" - affects quality, see below
    tries,              # 3 on GPU, 1 on CPU - resolved value, not requested
  },
  star_ladder,          # sorted, normalized decimals
  seeds,                # resolved per difficulty, never null
  output_format,        # v2 | v3
  njs, nps, bpm_override, offset_ms,   # null when defaulted, resolved otherwise
  converter: { version, mode, settings }
}
```

Three rules that matter:

**Record what ran, not what was asked.** bsgen resolves defaults itself: random seed when
omitted, device fallback, tries by device class. The service must resolve all of these before
invoking, pass every flag explicitly, and record the resolved values. Otherwise an artifact is
unreproducible and a bsgen default change silently alters output.

**`compute_class` and `tries` are quality, not just provenance.** Upstream 1.2.4 states the
no-GPU path "makes one try instead of three, so maps come much sooner but can land further
under the stars asked." A CPU artifact is measurably worse than a GPU artifact for the same
recipe. Including them in the fingerprint is correct - but it means migrating CPU to GPU
invalidates the cache. That is the honest cost of correctness. Mitigation below.

**The generator and converter halves are separately addressable - and need two keys, not one.**
Storing the Beat Saber intermediate beside the AeroBeat chart lets a converter change re-derive
charts in seconds instead of regenerating for minutes. But a single `ArtifactKey` containing
`converter` cannot deliver that: a converter change would produce a different key, making the
cached intermediate a cold miss. The implementable shape is two keys:

```
BsIntermediateKey = (provider, provider_map_id, generator_fingerprint, input_digest)
ChartKey          = (BsIntermediateKey, converter_fingerprint)
```

Generation cost attaches to the first. Conversion is cheap and attaches to the second. A
converter change invalidates only the second, which is the whole point.

**Also in the fingerprint, and missing from an earlier draft:**

- `weights_hash` - a hash of the actual model blobs. The fingerprint previously pinned
  `bsgen_commit` and the worker image but not the weights, and the integration plan records
  weights changing under a stable HF repo id (`cata121/bsgen-1.0`). Without this, the fingerprint
  can be stable while output changes. This is the same defect class as the missing input digest.
- `converter.settings` must be an enumerated, versioned struct - not an open grab-bag. In
  particular `repeatedGuardReplaceChancePercent` is the single largest lever on chart character
  (default 0 gives 56% guards at ExpertPlus; 100 gives 5%). A hash over unspecified "settings"
  is not stable across code changes that add one.
- The packaging step. Zip layout, cover handling, and where `Info.dat` metadata comes from are
  deterministic functions of the archive and have already caused a failed delivery. They are
  pipeline inputs, not invisible post-processing.
- `star_ladder` must normalize numeric form so `2.5`, `2.50`, and `"2.5"` hash identically.

## Multi-version cache strategy (decided 2026-11-28)

Derrick's decision: stay current with upstream bsgen, hold multiple versions server-side, let
AeroBeat builds request a specific version or default to "latest", and treat a cache bust as a
deliberate call made when a release is worth it.

This is supported directly by the recipe fingerprint - a different bsgen version is a different
`generator_fingerprint`, so artifacts from several versions coexist without conflict. The cache
is not one corpus; it is a corpus per generator version.

### Retention tiers, because full corpus per version is unaffordable

Holding artifacts for several versions is storage-cheap. *Generating* them is not: GPU hours are
the dominant cost of the whole system, so a full corpus per version multiplies the largest line
item. The workable shape:

| Version | Corpus coverage |
|---|---|
| Latest | Full, continuously backfilled by popularity |
| N-1 | Frozen - retained exactly as it was when it stopped being latest |
| Older | Specific maps and pinned builds only, not a full corpus |

This preserves rollback safety and A/B comparison without paying full cost per version forever.
Dropping a version reclaims storage cheaply.

### Version selection in the API

Requests carry an optional generator version:

```
{ provider, mapId, mode, bsgenVersion? }   # omitted -> "latest"
```

Resolution rules:

- **Released AeroBeat builds must pin an explicit version.** A production client floating on
  "latest" would change chart behaviour when the server deploys a new bsgen, with no client
  release and no user-visible reason. That is hard to debug and worse to explain.
- **"latest" is allowed for internal testing and for guests browsing the warm cache**, where
  floating is harmless because nothing is being generated for them.
- A request for a version whose corpus does not contain the map is a normal cold miss *for that
  version* - it does not fall back to another version silently. Falling back would reintroduce
  exactly the "silently different bytes" problem the input digest fix eliminated.

Note the interaction: pinning requires retention. The reason to keep N-1 is not only rollback -
it is that a pinned production build needs its version to still exist.

### Two invalidation levers, and they are different things

- **Version promotion.** A new bsgen becomes "latest" and backfilling begins. Old version stays
  servable. This is the only lever that changes what a *floating* client receives.
- **Per-map invalidation.** One map's artifact is bad - poor audio, a technically-valid-but-bad
  generation - and needs regeneration without touching anything else. Must exist as a targeted
  operation. A version bump to fix one map is a sledgehammer.

Neither lever requires a migration, because version is a first-class cache dimension rather than
an embedded assumption.

### The cost of version churn, stated honestly

Upstream shipped 17 commits between 1.1 and 1.5.3 in about a month. If every release got a full
corpus, the dominant cost line would grow linearly with upstream activity, which is not a
relationship worth accepting. Popularity-ordered backfill is what keeps this bounded: a new
version gets the top N maps first, and the long tail fills only if demand justifies it.

## Reconciling the CPU/GPU cache split

Because `compute_class` is in the fingerprint, a CPU-era artifact and a GPU-era artifact for the
same map are different cache entries. Two rules keep this from becoming a mess:

1. A `min_compute_class` setting on the serving layer. Under GPU-only serving, CPU artifacts are
   marked servable-for-fallback or regenerated, per configuration. Never silently served as
   equivalent.
2. Precompute and cold generation both run GPU. CPU exists as an emergency fallback when GPU
   capacity is unavailable, and its output is labelled as such.

Given a full ladder takes 25-90 seconds on a commodity GPU, there is little reason to run CPU
in production at all. **Recommendation: pin production to GPU, return `compute_unavailable` when
no GPU capacity exists, and delete the fallback tier entirely.** An honest queue delay beats a
worse chart the athlete cannot distinguish from a good one, and it removes a whole servability
matrix. Keep `compute_class` in the fingerprint for provenance; drop the fallback policy.

**Concurrency is one generation process per GPU, measured, not computed.** bsgen derives
`parallel = floor(free_vram_GB / 1.0)`, which on a 10 GB card implies ~9 concurrent generations.
That arithmetic is wrong in practice - five concurrent runs on a 10 GB card caused CUDA OOM and
two had to be rerun sequentially. Size concurrency at 1 per GPU and scale by adding GPUs, not by
packing more onto one card.

**Workers pull from the queue; they are not provisioned per job.** Provisioning a GPU instance
per generation would put 3-10 minutes of cold start against 25-90 seconds of work. Long-lived
workers claiming from the queue also remove worker provisioning from the infrastructure seam
entirely.

## Admission and tiers

Tiers are a queue priority and a rate limit. They are **not** a separate code path. One pipeline,
one cache, with an admission policy in front.

| Principal | Cached songs | Cold generation | Playlists | Batch upload |
|---|---|---|---|---|
| Guest (no token) | Yes | No - sign in to request | No | No |
| Free | Yes | Small daily quota, low priority queue | No | Single songs only |
| Paid | Yes | Larger quota, priority queue | Yes | Folder batch |
| Admin | Yes | Unrestricted | Yes | Yes |

Playlists are paid-only deliberately: a playlist is many songs at once, so it consumes quota an
order of magnitude faster than a single request. Gating by tier rather than by unit cost keeps the
rule simple and matches what an athlete is actually buying.

**Precise reading of decision 3.** "Any authenticated athlete can trigger a cold generation" means
there is no *tier gate* on cold generation - every authentic athlete can request one. It does not
mean unlimited: quota and queue priority still apply, or the abuse model below is meaningless.
An earlier draft left this ambiguous enough that an implementer could reasonably code the flat
reading. Stated plainly: **no tier is excluded from cold generation; every tier is bounded.**

**Guest has no token.** `resolvePrincipal` must accept an absent token and return a Guest
principal. The guest path is the warm path only, and it is the path stage 2 ships - so this must
be in the contract from stage 2, not stage 4.

### Bot defense, given that abuse here is breadth not volume

This is the unusual part. A rate limit per account does not help much, because each abusive
request is for a *different, legitimately novel* song. Nothing dedupes, nothing is cached, and
every request costs a real generation. The attack is compute exhaustion dressed as normal demand.

Four controls, cheapest first:

**Proof-of-work at signup**, in the account system. Costs a human a fraction of a second,
costs a farm real money multiplied across thousands of accounts. Highest leverage, nearly free.

**Deferred generation for unproven accounts.** A cold request from a young account is queued at
low priority and served in hours, not seconds. This is the actual defense: the queue drains at a
fixed GPU rate regardless of how much demand exists, so total cost is bounded by fleet size
rather than by attacker effort. It converts an unbounded cost into a fixed one.

**Reputation ladder.** New account, small cold quota. Established account, larger. Expensive
operations gated behind history, which bots cannot fake cheaply.

**Per-map and global circuit breakers.** If one account requests 50 distinct uncached maps in an
hour, that is anomalous and should throttle regardless of nominal quota.

Note what is deliberately absent: CAPTCHA on every request, device fingerprinting, and
aggressive IP blocking. All three hurt real users more than bots and none address the
breadth attack directly.

## The artifact payload question (resolved 2026-11-28)

This is the highest-risk unresolved item in the plan, and an earlier draft buried it as a
storage question.

**Verified 2026-11-28** in `aerobeat-web-vendor-beatsaver/src/archive.js`: `Info.dat` must
reference song audio, resolution is unconditional, and a missing audio entry is a hard failure
(`"Info.dat does not reference song audio"` / `"Info.dat audio path is absent from archive"`).
An audio-free archive is **not importable** by AeroBeat today.

That collides with the non-goal above. There is no option that is both "redistribute no audio"
and "serve full packages" - the three candidates are:

1. **Serve full packages with audio.** Simplest for the client, imports cleanly, and is
   redistribution. For a product with paid tiers this is a legal exposure, not a footnote.
2. **Serve charts only, with client-side audio resolution.** No redistribution, but the client
   must already hold matching audio and there is no mechanism for that today.
3. **Serve charts plus a signed package assembled on the device.** The client fetches the chart
   from us and the audio from wherever the athlete legitimately has it, then assembles locally.
   Most correct, most work, and it changes the client.

**Resolved 2026-11-28 (Derrick).** AeroBeat accepts only a final complete payload for play. It
does not know or care where the package came from, but the package carries fingerprints and a
manifest so provenance can surface in the UI and debugging is possible.

The service **does not store audio as part of the map corpus.** Per provider:

**BeatSaver (primary).** Audio comes from the BeatSaver API. The worker fetches it, uses it for
generation, and discards it. Cache lookup is by `(provider, providerSongId)` - BeatSaver supplies
those primitives. The server therefore holds the song only transiently, for the duration of the
job. Playlist IDs are supported on the same model, and playlists consume athlete quota much
faster, which is why playlist support is reserved for paid tiers.

**YouTube.** Preferred path: the athlete's machine extracts the audio from the video and passes
it to the service, doing the work on a separate thread. Fallback: server-side extraction via
yt-dlp, which accepts the corresponding risk. Cache identity is the YouTube video ID. Two
consequences accepted deliberately: similar-sounding videos hit the cold cache separately
(better than serving the wrong song on a similarity heuristic), and yt-dlp is an ongoing
maintenance burden. Playlist support works the same way and burns quota faster.

**Personal uploads.** Simplest case - identity derives from uploaded audio hash plus supplied
metadata. Rare and low-priority for a casual game, but supported. Supports batch folder upload
on paid tiers; free signed-in users get single songs, queued, without priority.

### What this means for storage

Audio is transient working state, not stored product. So:

- The BlobStore holds **charts and package metadata**, and may hold audio only under a short
  lifecycle (hours, not days) for retry and re-conversion within a job window.
- The CDN serves chart payloads, not audio masters. The egress story is chart-sized.
- The `audio_sha256` recorded on each artifact is a fingerprint for cache identity and debugging,
  not a reference to stored bytes.

This resolves the earlier tension: intake requires an audio path in `Info.dat`, and the *package*
carries it, but the service does not retain audio as a durable corpus entry.

**Still unverified:** whether the athlete-side YouTube extraction path is buildable, and whether
packages without embedded audio (if the athlete already has it) can be assembled client-side. Both
are stage-0.5 questions, not blocking for BeatSaver which is the primary provider.

## Request flow

### Warm (cached)

```
client -> POST /v1/requests {provider, mapId, mode}
       <- 200 {artifacts: [{difficulty, url, sha256}]}
```

No queue, no generation. Signed URL straight to a CDN origin.

### Cold (not cached)

```
client -> POST /v1/requests {provider, mapId, mode}
       <- 202 {requestId, statusUrl, estimatedSeconds}
       -> GET /v1/requests/{id} -> queued | running | ready | failed
       <- on ready: same artifact list as warm
```

Generation of a full ladder takes 25-90 seconds on GPU but must be treated as minutes in the
contract, because queue wait is variable and a cold map also needs provider fetch and audio
normalization before generation starts. **It cannot be a synchronous endpoint.** Holding an HTTP
connection open through a queue wait is not viable regardless of what the gateway allows.

The `estimatedSeconds` must account for intake, not only generation, and the API needs a distinct
`audio_unavailable` failure - provider deleted, region blocked, archive corrupt - because that
is not the user's fault and is not a generation failure.

### Idempotency

The cache key does the work. A duplicate enqueue for the same
`(provider, mapId, recipe)` cannot produce two runs: a unique constraint on that triple combined
with an atomic claim transition (`queued -> running` only if currently `queued`) means the second
worker finds nothing to claim and exits. This is the most important constraint in the system;
get it right and retries become boring.

Three mechanical rules it needs, unstated in an earlier draft:

- **Leases need durations, renewal, and a fencing token.** A worker whose lease expired must not
  be able to publish. Every write carries the fencing token; a stale token is rejected.
- **Blob before index.** Write the artifact bytes, then transition the index row to `ready`.
  A `running` row with no blob is reconciled back to `queued` after lease expiry. The reverse
  order produces a `ready` row pointing at nothing, which is a user-visible bug; a dangling blob
  is harmless garbage.
- **A crashed mid-ladder run is neither `ready` nor finishable.** Per the integration plan, some
  configurations need one run *per difficulty*, so a ladder can have independent sub-jobs. Track
  them, or a crash leaves a half-ladder in an undefined state.

**No `Idempotency-Key` header in v1.** The natural idempotency above already means a retried
request resolves to the existing row and returns the same `requestId`. An explicit key would add
body-comparison, storage with TTL, and a `409` class that a v1 client will get wrong - to guard
against a client bug that does not exist yet. Add it if a real need appears.

## Staged delivery

Each stage is independently useful. Do not build stage 4 before stage 2 has run on real songs.

**Stage 0 - Already done.** bsgen 1.5.3 verified on GPU, benchmarked, charts convert cleanly,
packages import into AeroBeat. See the integration plan.

**Stage 0.5 - Two half-day checks before spending any budget.** Both are cheap, both can
disqualify, and both were scheduled behind the most expensive stage in an earlier draft.

- **Artifact payload decision.** See the section above. Determines whether precompute produces
  servable artifacts at all.
- **Provider fetch spike.** Confirmed already: unauthenticated map detail and archive download
  work. Still unmeasured: bulk behaviour and terms. Also confirm the local BeatSaver corpus can
  substitute for provider fetching in stage 1 - it can, and that de-risks the whole precompute
  without touching the network.

**Stage 1 - Batch precompute, no service.** A script that takes a list of BeatSaver map IDs,
generates ladders, and writes charts to local disk plus a JSON index. Proves the pipeline at
scale and gives a corpus to playtest. This is where the real risk lives: does generation at scale
produce consistent quality?

Stage 1 reads from the **local BeatSaver corpus already on cookie** rather than fetching from the
network. That removes the provider as a dependency from the first real workload and is a
genuine de-risking that costs nothing.

Stage 1 must also implement the full packaging step, not just generation: correct zip layout
(files at archive root - `Info.dat`, `cover.jpg`, `song.egg`, `*Standard.dat`), and metadata
sourced from the provider archive rather than post-patched. Getting this wrong already cost one
failed delivery, and a corpus built with the wrong layout is a corpus that will not import.

Every artifact is gated through real validation before being recorded as usable:
`inspectBeatSaverArchive` for intake, `measure-chart.mjs` for conversion. A JSON shape check is
not sufficient - it passed archives intake then rejected.

**Stage 2 - Index and serve cached charts.** Wrap the stage-1 output in a read-only API. Warm
path only. No generation triggered by users. This is a shippable product on its own if the
precomputed catalogue is good enough.

**Stage 3 - Cold generation.** Add the queue, workers, and admission policy. Now `POST` can
enqueue. Build this only after stage 2 shows real demand for uncached maps.

**Stage 4 - Account integration.** Wire the real identity provider and enforce tiers. Until
this lands, a single trusted principal is acceptable for internal testing.

**Seam-first, not seam-last (decision 7).** The AWS vendor seam is designed and used from stage 1.
An earlier draft deferred it to a final "extraction" stage; Derrick chose to take the cost up
front rather than refactor later, and that is the right call given the vendor rule is already
established practice across the polyrepo.

Practically this means:

- `aerobeat-vendor-aws` exists from the start, not after the product works.
- The service depends on its own interfaces from the first commit. No stage is allowed to reach
  for S3 or SQS directly, because there is no later stage to clean it up.
- **Keep a local implementation anyway.** Filesystem blobs, SQLite index, SQLite queue, subprocess
  worker. Two reasons: it is the contract test the AWS adapter must satisfy, and it gives a
  genuine "run it on a laptop" mode that is far faster to iterate against than a provisioned
  stack. This is cheap insurance, not duplicated work.
- The extra cost is real and accepted: designing an interface before the product exists means
  some early guesses will be wrong. Mitigate by keeping the seam narrow and revising it while
  there is one caller rather than several.

**Stage 5 is removed.** There is no extraction stage because there is nothing to extract.

## Cost shape

Dominant driver is GPU instance-hours for generation, bounded by the queue-drain rate rather than
by request volume - which is exactly why deferred generation is the primary abuse control.

**Model weights are a real cold-start cost.** ~260 MB of `map.safetensors` per worker start,
fetched from Hugging Face by revision (`v1.5`). Bake weights into the worker image rather than
fetching at runtime: it removes a network dependency, removes a supply-chain surface, and makes
the image digest a meaningful fingerprint input. The integration plan already documents weights
changing under a stable HF repo id, so pin and hash them.

**The per-ladder estimate is optimistic.** The two benchmarked songs were 186 s and 264 s and took
25 s and 90 s. A corpus of 23,561 includes long songs, tempo changes, and awkward audio, and
`tries = 3` means the failure tail burns 3x. Plan the fleet from the worst decile, not the mean.

Ballpark for precomputing the whole BeatSaver corpus of ~23,561 maps at roughly 60-90 seconds per
ladder: on the order of 400-600 GPU-hours. On a single mid-range GPU instance that is roughly
two to three weeks; with a fleet of ten, two days. Worth noting that most of that corpus is
neither popular nor requested, so precompute should be popularity-ordered, not exhaustive.

Storage is genuinely cheap now that audio is transient rather than stored. Chart JSON is a few
hundred KB per ladder; audio is fetched per job and discarded. A corpus of 23,561 maps is a few
gigabytes of charts, not the ~140 GB a stored audio corpus would imply. CDN egress is therefore
chart-sized rather than master-recording-sized, which also removes the largest legal exposure
from the delivery path.

Absent from this estimate by design: NAT gateway data charges for provider fetching, and CDN
egress. Both are real but secondary to GPU time.

## Risks, ranked

**Generation quality at scale is unproven.** One song played well; 23,561 will include maps with
odd audio, tempo changes, and silence. Stage 1 exists specifically to find out.

**The provider fetch path has been verified, but only lightly.** Confirmed 2026-11-28: the
public API serves map detail by ID unauthenticated (`/maps/id/{key}`), and the returned
`downloadURL` yields a valid archive with no auth. The real BeatSaver "Numb" archive downloaded
(5.8 MB), passed `inspectBeatSaverArchive` with the expected manifest, and its computed provider
hash matched the CDN filename. Also confirmed: the API exposes NO rate-limit headers
(no `X-RateLimit-*`, no `Retry-After`), so throttling cannot be discovered by introspection and
must be handled conservatively with a self-imposed token bucket. Still unverified: the actual
enforced limit, behaviour under sustained bulk fetch, and whether the terms permit systematic
precompute of the whole corpus.

**Cache invalidation on bsgen upgrade is frequent, and is now a managed cost rather than an
accident.** Upstream shipped 17 commits between 1.1 and 1.5.3 in roughly a month. Resolved by
decision 8 (multi-version cache): each version keeps its own corpus, older versions stay servable
for pinned builds, and a full-corpus rebuild happens only when a release is judged worth it.
Residual risk is cost, not correctness - popularity-ordered backfill keeps a new version's
initial spend bounded, and the long tail fills on demand.

**Difficulty remains one tier warm at the low end.** Accepted by decision 9. Two things to keep
straight, so this risk is not overstated or understated:

- Playtest verdict was "within striking range" and a go. The measured gap is real (requested 1.2
  stars, self-estimated 2.4-3.0) but was judged acceptable for shipping.
- **Stage 1 cannot validate or invalidate this.** Calibration is a per-chart property, already
  measured, and already accepted. Stage 1 tests quality *at scale* (odd audio, tempo changes,
  long songs), which is a different question. Do not let one stand in for the other.

If it later becomes a complaint, the fix is a content-side thinning pass, not a service change -
`tools/retime.py` already exists for exactly that and was used on the delivered packages.

## Open questions

**Resolved 2026-11-28:**

1. **Artifact payload** - complete package, service stores no audio. See its own section.
2. **Precompute ordering** - a small sample from the existing cookie corpus first, to prove the
   system. That same corpus is reused for end-to-end testing.
3. **Mode** - both. Boxing is expected to take most of the ongoing work; Flow is close to done and
   plays well, Boxing is earlier in development.

**Non-blocking:**

4. Star ladder per map - fixed across the board, or derived from the map's own difficulty rating?
5. Does the account system exist yet, or does this service launch against a transitional trusted
   principal? (Three of the four originally-proposed repos hinge on this.)
6. Audio retention for *regeneration* purposes, separate from the delivery question: keep bytes to
   speed re-generation, or fetch on demand? Only relevant once item 1 is answered.
8. Which bsgen version is initially pinned for released AeroBeat builds, once the first corpus is
   built. "latest" at that moment, presumably, but it should be an explicit config value from
   day one rather than an implicit default.
7. Deletion and takedown. A "durable database of converted charts" with no deletion primitive is
   a liability rather than a feature. A provider deletion, a mapper removal request, or a rights
   complaint has no path today. The schema needs a tombstone field even if the workflow is manual
   at first.

## Implementation status (2026-11-28)

Pre-AWS build is done. Two public repos:

**`aerobeat-bsgen-service`** - the service. 46 tests, no network or GPU required.

- `src/domain/` - cache identity, admission, errors. No dependencies, no I/O.
- `src/seams/` - BlobStore, CatalogStore, QueueStore, ComputeRunner, Provider.
- `src/local/` - filesystem/JSON implementations; the contract the AWS adapter must meet.
- `src/pipeline/` - resolve, lookup, enqueue, claim, generate, gate, store.
- `src/api/` - framework-free handler shared by the Lambda adapter and a local server.

**`aerobeat-e2e-testing`** - 12 e2e cases + 23 contract cases. Real BeatSaver
archives through real AeroBeat intake; service HTTP surface against the real pipeline
with compute stubbed at the seam.

**Stage 1 passed.** Five real maps, full ladder, real GPU, real intake gate:
5aa2 24.9s, 25f 114.6s, 2b7f 104.0s, 4e0 15.5s, 1e1 41.2s. 5/5 playable.

**Bugs found by running it, not by testing it:** three, all in code that passed its
unit tests. `ServiceError` threw while being constructed, destroying the real error.
bsgen's `wrote <folder>` output was parsed as the last stdout line. And `wrote` names a
directory while the artifact is a sibling `.zip`. This is why stage 1 ran against real
hardware before AWS got involved.

**Docs:** `aerobeat-docs/docs/architecture/generated-chart-service-api.md` holds the
client contract - routes, error taxonomy, tier rules.

**Stress run passed.** 60 corpus maps, full ladder each: 60/60 playable, zero
failures, mean 30.4s, median 28.5s, range 11.9-66.1s. Scope limits recorded in
`aerobeat-bsgen-service/docs/stress-results.md` - popular maps only, no concurrency.

**Not done, deliberately:** AWS provisioning, `aerobeat-vendor-aws`, multi-version
retention, playlist and batch endpoints. All need Derrick.

`aerobeat-bsgen-service/docs/aws-seam.md` states what the adapter must satisfy and
the four decisions that need Derrick: region and instance shape, multi-version
retention depth, regeneration audio retention, and the takedown workflow.

## Provider-agnostic audio phase (2026-11-29)

**Correction.** Earlier sections say the service stores charts only. Until commit
5253f65 it did not: it stored bsgen's full package, song included.

**Now:** the gated package is split. The song is dropped and
`aerobeat-generation.json` records the audio source, how to verify it (SHA-256, or
duration for extracted YouTube audio), and the edits bsgen made before timing notes:
up to 2 s lead-in silence and a loudness gain. The client fetches the original audio,
replays the edits, and rebuilds the package. One design for BeatSaver, uploads and
YouTube; the YouTube server fallback sends audio once and keeps it at most 24 h.
Verified on a real package: 0 ms lag, correlation 1.0, passes real intake. Charts zip
27 KB versus 2.4 MB.

**Also done:** version tiers (legacy/stable/preview, backfill stable only), admin
takedown with tombstone and audit log, and a fix for failed queue items being
stranded forever.

**Decisions (Derrick):** us-east-1, g6.xlarge, 24 h audio retention, tombstone
takedown, Sparks as a backfill option. Spark registry work filed as `dshoa-aeolc`
(DSH Coordinator). Spark Center Coordinator offers spark-b during DeepSeek pauses; the
recipe uses all four Sparks at ~110 GiB each, so it is one or the other.

**Spark benchmark done (spark-a, Derrick's redirect):** 60/60 playable, mean 44.8 s
per map, 1.49x cookie's 3080. One process used ~2.2 GiB and ~28% GPU, so running
several at once should help but is unmeasured. Full catalogue on one process: ~12 days
on a Spark, ~8.3 on cookie. Details in `aerobeat-bsgen-service/docs/stress-results.md`.

**Pre-AWS build-out (2026-11-29, while Derrick sets up the IAM key):**
- Concurrency: 4 processes per Spark is the sweet spot (1.72× one process, GPU 96%);
  two Sparks scale near-linearly (2.72×). Top 2,000 maps ≈ 16 h on one Spark.
- Browser assembly in `aerobeat-web-content-authoring`; on real Numb it matches the
  Node reference to 5 ms and passes real intake. A browser Vorbis encoder still has to
  be chosen; it is injected.
- BeatSaver allows cross-origin downloads, so no relay is needed.
- `aerobeat-vendor-youtube`: server-side yt-dlp (Derrick: plain browser, no wrapper).
  **Risk:** YouTube's bot check blocked both pico and cookie. It probably needs a
  dedicated account's cookies, which is a policy call for Derrick.
- `aerobeat-vendor-aws`: S3 and DynamoDB stores, fenced queue, contract-tested against
  emulators.
- Bug fixed: the cache keyed on the caller's id, so a URL and a bare id were two maps.

**YouTube (2026-11-29):** the bot check depends on the network. pico and cookie (UCF
campus) are blocked even with PO tokens; the Sparks' home Charter connection works
without them. A backfill mirror is live on spark-d `~/aerobeat-audio`, CPU and network
only, capped at 120/hour, with a path setting for the later move to a home NAS. Derrick:
YouTube is an experimental paid feature with per-athlete and overall hourly caps.
Whether AWS needs a home-network relay for live requests is checked once the key exists.

**Server-side conversion (Derrick, 2026-11-29, all providers):** the job now generates,
converts with AeroBeat's own converter, validates, and stores Flow/Boxing packages plus
the raw bsgen charts. The client attaches the song and exports AEROPKG1; no Beat Saber
parsing or conversion on the client. First no-fakes YouTube run passed: mirror ->
spark-b bsgen 68 s -> conversion 1.7 s -> Chromium -> AeroBeat runtime, 0 ms timing lag.
Driver: `aerobeat-e2e-testing/scripts/real-youtube-run.js`.

**Pre-AWS build-out done (2026-11-29):** scripted host setup
(`ops/setup-gpu-worker.sh`, `aerobeat-vendor-youtube/ops/setup-mirror-host.sh`);
queued requests (202 + job), worker (`scripts/worker.js`), job status; real usage
accounting (daily quota, 10/h YouTube per athlete; local and DynamoDB); weights hash
from model files; ffmpeg.wasm encoder; upload provider. Bugs found on the way: plain
errors with known codes became `internal`; uploads unresolvable after audio deletion.

**Deferred:** AeroBeat app integration, to plan with the AeroBeat Coordinator (demo
needs plus the theming/artwork work).

**AWS live (2026-11-29):** key installed; agent policy rev 4 (only AeroBeat resources
changeable, tag-on-create, DNS only under api.*). API deployed to
https://api.aerobeat-workouts.com via `aerobeat-vendor-aws/ops/deploy.sh`; live smoke
test passed. GPU quota (L-DB2E81BA, 8 vCPU) pending AWS review.

**Next:** GPU worker on AWS once quota lands; YouTube from AWS test; real accounts.

**Earlier next list (needs AWS key):** GPU worker on g6.xlarge, API front door, CloudFront,
quota request. Access steps: `aerobeat-bsgen-service/docs/aws-access-setup.md`.

## Supporting repos this work implies

Beyond the two service repos, three pieces of supporting work follow directly:

**`aerobeat-e2e-testing`** - created 2026-11-28, pushed to `AeroBeat-Workouts/aerobeat-e2e-testing`.
Scaffolded before the service, so acceptance rules and error codes are encoded while behaviour is
designed rather than retrofitted.

Current state: 27 cases passing (23 unit, 4 e2e). The e2e suite fetches real BeatSaver archives and
runs them through real intake (`inspectBeatSaverArchive`) and real conversion (`measure-chart.mjs`).

`src/error-codes.js` is the published client contract - 16 codes with HTTP status and retryability.
Codes emitted by the vendor layer (`archive`, `unsupported`) are mapped onto it so clients see one
stable set of strings. Writing the taxonomy against real intake surfaced two codes the first draft
was missing entirely.

Fixture note: archives are fetched by map id, never committed, since they contain third-party
audio. Two candidate map ids in the first draft were invented and 404'd - ids must be verified.

**`aerobeat-docs`** - existing repo (note: the "web" prefix was already dropped; there is no
`aerobeat-web-docs`). Error codes and provider/API documentation belong here. Error taxonomy
should be written as responses are implemented, not retrofitted - the meaningful distinction
between `audio_unavailable`, `provider_payload`, `quota_exhausted`, and `compute_unavailable`
shapes what the client can tell an athlete.

**Archive the legacy Godot repos.** Confirmed out of use now that the web stack is the product.
Archive rather than delete - gets them out of the way without losing history.

## Validation approach

The acceptance oracle for a generated package is AeroBeat's own intake and converter, not a JSON
schema check. A hand-rolled structure check passed archives that intake then rejected. Every
stage must validate through:

- `inspectBeatSaverArchive` in `aerobeat-web-vendor-beatsaver` - real archive intake
- `measure-chart.mjs` in `aerobeat-web-content-authoring` - real conversion, with punch, guard,
  and obstacle counts

Both are cheap and both catch classes of defect that shape checks miss.
**2026-11-30 (on-demand AWS GPU worker, done):** API starts a worker (g6 → g5 → g4dn,
any us-east-1 zone) when work is queued; worker drains the queue and self-terminates
after 10 idle minutes. Live e2e passed (BeatSaver 562b2: generated, converted, served,
worker terminated). Bugs fixed on the way: Info.dat v4 song lookup, bsgen crash on an
unrated difficulty, zip missing on the image, GPU capacity fallback. Licensing: MIT code
+ CC BY-NC 4.0 art/docs applied across 26 repos (gambit-bsgen stays AGPL-3.0).
Next: Spark workers first, AWS as overflow (needs Spark Center windows).
