# Gambit bsgen: AeroBeat automapper integration

**Date:** 2026-10-25
**Status:** First playtest package produced and validated. Awaiting Derrick's AeroBeat playtest.
**Agent:** Pico
**Owner:** Derrick (playtest acceptance), Pico (integration and generation)

## Goal

Replace the stalled BeatWeaver automapper effort with `bsgen`, and prove it by producing a
playable Beat Saber map package that AeroBeat can import and that Derrick can playtest.

## Why bsgen instead of BeatWeaver

The prior `gambit-beatweaver` work (fork of `asfilion/beat-weaver`) could not reach a playtest.
Two independent blockers, neither of which was a tool problem:

1. **No released model.** BeatWeaver ships training code, not weights. Anyone wanting output had
   to download a large chart corpus and train a 62M-parameter model on a 24 GB GPU first.
2. **Training-rights gate.** Its plans concluded that bulk-training on BeatSaver community charts
   needs a rights determination before it is defensible, because the BeatSaver terms restrict
   reuse of community content. That gate was never cleared, so no model was ever produced.

`bsgen` avoids both. Upstream `cata02222/bsgen` publishes an already-trained `bsgen-1.0` model
(65M parameters) on Hugging Face. We call a released model instead of training one, so there is no
corpus to assemble and no training-rights question about *our* run. The upstream software is
AGPL-3.0.

This plan does **not** re-open the rights question for redistributing community charts or audio.
Our generated maps come from model inference on a locally held track, and the private test corpus
stays private.

## What we established

- Fork: `GambitGamesLLC/bsgen` (public, `isFork: true` off `cata02222/bsgen`).
- Local checkout: `/home/derrick/.dsh/projects/aerobeat/gambit-bsgen`, `origin` = Gambit.
- Runtime: Pico, AMD Phoenix1 (no CUDA), so inference runs on CPU with a CPU-only torch wheel.
  Python 3.12, ffmpeg 6.1.1 present.
- The AeroBeat intake path accepts what bsgen emits. `aerobeat-web-vendor-beatsaver` parses
  declared beatmap majors 2, 3, and 4, and accepts Info `2.1.0` and difficulty `2.6.0`
  declarations, which `bsgen/export.py` writes. Its content-authoring owner normalizes **every**
  Standard difficulty in canonical Easy → Normal → Hard → Expert → ExpertPlus order, which is
  exactly the multi-difficulty shape bsgen's `--stars` mode produces.

## Test case

Reference map: BeatSaver `5aa2` — "Numb" by Linkin Park, mapper Rigid, 110 BPM, 186 s,
score 0.9526, 2146 upvotes. It contains **only** an Expert chart (NJS 16, 524 notes, ~2.8 NPS).

That is the ideal control: the community left the on-ramp missing, so generating Normal through
ExpertPlus is a real use case rather than a synthetic one. Ground truth exists for one difficulty,
so generated density can be compared against a human chart of the same song.

Audio source: the locally held private intake corpus on Cookie
(`/dev/sda2` NTFS, mounted read-only at `/mnt/bsarchive`). This audio is **not** committed, not
redistributed, and exists only to produce a private playtest artifact.

## Execution tasks

1. [complete] Fork `cata02222/bsgen` to `GambitGamesLLC/bsgen`; clone to
   `/home/derrick/.dsh/projects/aerobeat/gambit-bsgen`; confirm `origin` and upstream parent.
2. [complete] Mount the Cookie corpus read-only, query its SQLite catalog, and select the
   Expert-only Linkin Park reference map. Copy the reference ZIP to `testdata/` locally.
3. [complete] Build a CPU Python environment: venv with CPU torch 2.14.1, `pip install -e .`,
   and fetch the released `bsgen-1.0` map + timing models from Hugging Face.
4. [complete] Generate four difficulties (Normal/Hard/Expert/ExpertPlus) at fixed 110 BPM,
   seed 20261025, v2 format, each generated in its own run so lower difficulties could drop
   walls and bombs independently.
5. [complete] Validate the package: ZIP CRC, version declarations, canonical difficulty order,
   and note-density ramp. Result: 1.26 / 2.20 / 2.47 / 2.85 NPS, strictly ascending.
6. [complete] Package ready for playtest (path below).
7. [pending] Update repo documentation with the integration findings once playtest results land.

## Playtest package

```
/home/derrick/.dsh/projects/aerobeat/gambit-bsgen/out-v3/Numb (bsgen, Linkin Park).zip
```

"Numb" by Linkin Park, 110 BPM, four difficulties. Normal has no obstacles, Hard has walls only,
and Expert/ExpertPlus carry walls. No bombs in any difficulty. The package keeps the original
`cover.jpg` and `song.egg` from the reference map.

What the playtest should settle:
- Do generated patterns feel like Beat Saber, or like arbitrary note placement?
- Is the Normal → ExpertPlus ramp actually playable at each level, or are steps too large?
- Does the model's wall placement create unfair obstruction?
- Would this pass as a community map, or only as a rough draft?

## Validation approach

Validate at the boundary that matters: does the generated ZIP parse under the same rules
AeroBeat's intake applies, and does each difficulty carry a plausible, ordered density ramp?

Concretely:
- ZIP central directory readable, no encryption, entries limited to the expected files.
- `Info.dat` declares `_version` 2.1.0 with a single Standard set whose difficulties ascend
  Easy → ExpertPlus in rank order.
- Each difficulty file declares `_version` 2.6.0, parses as JSON, and has non-empty `_notes`.
- Notes per second increases monotonically from Normal to ExpertPlus.
- The ExpertPlus density is compared against the human Expert reference (~2.8 NPS at Expert),
  so the generated ramp brackets real difficulty rather than floating free.

A green JSON parse is not playtest acceptance. Only Derrick playing the package in AeroBeat
settles whether the output is usable.

## Gates

- Do not commit the private corpus audio, any `song.egg`, or generated packages to Git. `out/`
  and `testdata/` stay out of tracking.
- Keep the AGPL-3.0 license and upstream attribution intact in the fork.
- Do not add AeroBeat product code in this slice. This is a generation and packaging proof;
  wiring a bsgen provider into AeroBeat is a separate decision after playtest results.
- No cloud inference, no training run, no publication of derived weights.

## Open questions for Derrick

- Whether to wire bsgen into AeroBeat as a first-class generation provider after the playtest.
- Whether generated maps need a distinct provenance marker in AeroBeat's library UI so players
  can tell AI-generated charts from community charts.
## Generation findings

Practical notes from the first real runs, so the next person does not rediscover them.

**`--stars` does not guarantee an ordered ramp.** The first four-difficulty run requested
3.5/5.5/7.5/9.5 and produced an *inverted* top end: Expert reached 3.26 NPS while ExpertPlus fell
to 3.03. Star ratings steer density loosely, not monotonically. Widening the spacing to
2.5/4.5/6.5/9.0 produced a clean ascending ramp. Treat star values as a hint and always measure
the output.

**`--nps` is a single global value, not one per difficulty.** It is also measured over the whole
song rather than per level, so it cannot pin a per-difficulty ramp in one multi-star run. Passing
several values fails argument parsing.

**Lower difficulties need their own runs.** `--no-walls` and `--no-bombs` apply to every difficulty
in a run, so per-difficulty object control means generating each level separately and merging.
Without this, Normal carried more total wall-time than ExpertPlus (168.8 vs 67.6 wall-beats),
which reads as the easy chart being more obstructed than the hard one. Many walls also arrive
with a 0.04-beat duration, which is effectively an instant obstacle.

**Metadata is generic by default.** `Info.dat` comes out with the song title as the audio file
stem, an empty artist, no cover, and `bsgen (AI-generated)` as the mapper. AeroBeat will import it
as an anonymous map unless it is patched.

**CPU inference cost.** On Pico (AMD Phoenix1, no CUDA) a 186-second song takes roughly 2-4
minutes per difficulty at full 16-core load. A GPU would be substantially faster; nothing in the
pipeline requires one.

## Open findings for later

- The 0.04-beat wall artifacts suggest the exporter writes near-zero obstacles that should
  probably be filtered. Not fixed, since it is upstream behavior and playtest has not landed.
- `Info.dat` metadata patching is a local post-process. If bsgen becomes a real AeroBeat provider,
  metadata should come from the caller rather than being rewritten afterward.

## Second track: RÜFÜS DU SOL — "On My Knees"

Derrick supplied a YouTube link (`y7fudcFIlZs`) for a third-party playtest in Flow mode.

**Audio acquisition.** System `yt-dlp` (2024.04.09) could not reach YouTube's player API —
"Precondition check failed" on every client. Upgrading inside the project venv to 2026.10.21
fixed it; the system binary was left untouched. Downloaded 4:24 of audio, converted to
`song.egg` (Ogg Vorbis) for the package.

**BPM detection: use bsgen's timing model, not librosa.** librosa estimated 117.45 BPM starting
at 18.855 s. bsgen's own timing model said 120.002 BPM at 0.016 s. Scoring both against the
onset-strength grid settled it decisively: 120.002 scored 4.23, while 117.45 scored 1.33. The
librosa figure was off by ~2.5 BPM, which over four minutes would drift the chart progressively
out of sync. Treat bsgen timing as authoritative and librosa only as a loose sanity check.

**Generated ladder** (BPM 120.002, offset 65 ms, seed 20261026), generated above target then
thinned with `tools/retime.py`:

| Difficulty | Notes | NPS | Target | Walls |
|---|---|---|---|---|
| Easy | 478 | 0.95 | 0.88 | 0 |
| Normal | 569 | 1.13 | 1.24 | 0 |
| Hard | 846 | 1.68 | 1.67 | 58 |
| Expert | 1095 | 2.17 | 2.17 | 0 |
| ExpertPlus | 1337 | 2.65 | 2.78 | 1 |

**Model variance to watch.** On this track bsgen produced almost no obstacles at Expert and
ExpertPlus (0 and 1 walls), where the Numb charts carried 130-170. Wall density is clearly
song-dependent and not something `--nps` controls.

## Audio delivery constraint

The package embeds the commercial master as `song.egg`. AeroBeat's source manifest requires a
resolvable audio entry (`audioPath` is mandatory in `aerobeat-web-vendor-beatsaver`), so an
audio-free variant is **not importable** — the choice is not "embed vs reference", it is
"distribute this build or not".

Handing the package to a third-party playtester therefore redistributes a major-label recording.
Derrick must decide explicitly. Options: send as-is to a trusted internal playtester, test it
himself only, or substitute a distributable track and re-run the same pipeline.

## AeroBeat converter findings (On My Knees)

Ran all five generated difficulties through AeroBeat's own converter
(`aerobeat-web-content-authoring/scripts/measure-chart.mjs`) rather than trusting bsgen's own
reporting. All five convert successfully. Note the script expects `info.dat` lowercase and a file
named `ExpertStandard.dat`, so each difficulty needs its own directory with those exact names;
otherwise it fails `spawn_timing_bpm_invalid` for reasons unrelated to the chart.

Source notes convert to authored beats as follows:

| Difficulty | Source notes | Punches + guards | Punches | Guards | Guard share |
|---|---|---|---|---|---|
| Easy | 478 | 436 | 413 | 23 | 5% |
| Normal | 569 | 369 | 330 | 39 | 11% |
| Hard | 846 | 459 | 294 | 165 | 36% |
| Expert | 1095 | 546 | 435 | 111 | 20% |
| ExpertPlus | 1337 | 653 | 289 | 364 | 56% |

**Guard density rises with difficulty, which is backwards for a punch-to-the-beat fantasy.**
At ExpertPlus more than half of all authored beats are blocking guards. This is not a bsgen
problem and not something note density can fix: it comes from the converter collapsing
adjacent same-hand opportunities into guards at high source density.

**The knob that fixes it is `repeatedGuardReplaceChancePercent`, which defaults to 0 (off).**
Measured on ExpertPlus:

| Setting | Punches | Guards | Guard share |
|---|---|---|---|
| default (0) | 289 | 364 | 56% |
| 50 | 417 | 187 | 31% |
| 100 | 492 | 24 | 5% |

`repeatedPunchSwitchChancePercent` had no measurable effect on these charts at any value tested;
only the guard-replacement knob moved the ratio.

Practical consequence: when evaluating generated charts in Flow, set
`repeatedGuardReplaceChancePercent` high before concluding a chart is poorly shaped. A large part
of the perceived quality gap at high difficulty is this converter default, not the generator.

## Two delivery variants prepared

Rather than block on the audio question, both paths now exist in `~/Downloads` on pico.

**1. `bsgen-OnMyKnees-RUFUSDUSOL-flow50pct.zip`** (6.0 MB, `8474ee09…bfe8df`)
The real track. Full musical evaluation, identical to what Derrick hears. Embeds the official
master, so it must not leave Derrick's control without a decision.

**2. `bsgen-OnMyKnees-CLICKTRACK-distributable.zip`** (348 KB, `fbe4b505…9a6617`)
The identical charts with the audio replaced by a synthesised 120.002 BPM click track — accent on
each beat, softer tick on the off-beat, 263.43 s to match. No third-party recording, so it can be
handed to an outside playtester freely.

Confirmed through AeroBeat's converter that the click build produces byte-identical authored
output to the real-audio build (ExpertPlus: 289 punches, 364 guards, 1 weave, both variants), so
chart evaluation is unaffected. Only musical feel is lost.

Recommendation: use the click track for a third-party playtester's structural feedback (is the
chart readable, are patterns fair, does density feel right), and the real-track build for
Derrick's own musical judgement. The one thing a click track cannot answer is whether the rhythm
matches the music.

## Delivery decision (2026-10-26)

Derrick resolved the audio question directly. The playtest happens **locally on pico** and is not
distributed, so the embedded-master build is the one in play. For real AeroBeat use the intended
architecture is: store the generated chart conversions from bsgen, and have the user's own device
obtain the audio through a separate mechanism. Rights management of the user's audio is out of
scope for this workstream and is a separate discussion.

The click-track variant was built to cover a distribution case that does not apply here. It stays
in the repo tooling as a reusable option but is not the deliverable.

**Deliverable for playtest:** `~/Downloads/bsgen-OnMyKnees-RUFUSDUSOL-flow50pct.zip`

## Final results

Delivered a five-difficulty Flow package for RÜFÜS DU SOL "On My Knees" generated by the
`GambitGamesLLC/bsgen` fork and thinned to AeroBeat's 50%-of-BeatSaber density target.

- Audio: YouTube `y7fudcFIlZs`, 4:24, 120.002 BPM at 65 ms first-beat offset.
- Ladder: Easy 0.95, Normal 1.13, Hard 1.68, Expert 2.17, ExpertPlus 2.65 NPS.
- Validated against AeroBeat intake rules and run through AeroBeat's own converter; all five
  difficulties convert cleanly.
- Package: `~/Downloads/bsgen-OnMyKnees-RUFUSDUSOL-flow50pct.zip` (6.0 MB, sha256
  `8474ee093ff1efbd351bc53b8f81a65409b631925c07d3206d20f4b414bfe8df`).

Open items carried forward, not blocking this package:
- Converter guard density rises with difficulty (56% guards at ExpertPlus) and is controlled by
  `repeatedGuardReplaceChancePercent`, which defaults to 0. Should be raised before judging
  high-difficulty charts.
- bsgen charts are flat in intensity across a song; per-section shaping is the next quality lever.
- Wall density varies wildly by song and is not controlled by `--nps`.

## bsgen 1.1 - full defaults ladders, both songs

Merged upstream 1.1 (3 commits, 1784 insertions, no conflicts) and regenerated both test songs
with every setting at its default, one run per difficulty. 1.1's own changelog lists: new map
model better at low and mid stars, better BPM timing including tempo changes, replays, per-star
note speed, no bomb floods, progress bar. Model weights did change: a new `map.safetensors`
blob (259,347,176 bytes) downloaded from the same HF repo id, `cata121/bsgen-1.0`.

Star values chosen inside bsgen's own bands so the tool names each level.

| Song | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| Numb (110.042 BPM) | 1.22 | 1.39 | 2.20 | 2.62 | 2.88 |
| On My Knees (120.002 BPM) | 0.91 | 1.22 | 1.64 | 2.27 | 2.33 |

Notes-per-second over actual note span. Both ladders are now monotonic, which the 1.0 builds
were not (On My Knees had ExpertPlus below Expert).

**Easy is now genuinely Easy on On My Knees.** 0.91 avg NPS over 1.60 in its busiest window,
only 3% of notes within 0.25 s of the next, 99% timeline coverage. That is real Easy density and
it needs no post-processing.

**Easy is still hot on Numb.** 1.22 avg and 2.20 in its busiest window at 12% rapid notes. Playable
but not Easy. Compare the 1.0 candidate, `--stars 3.0 --nps 1.6`, which reached 1.07 avg at 4%
rapid but only by thinning notes away. On Numb the honest options are lower stars (which starves
the model and opens dead zones) or a post-pass.

**Per-star NJS now ramps properly:** 3 star 13, 4.5 star 15, 6 star 16, 8 star 17.5, 9.5 star 19.
Under 1.0 everything collapsed toward one value. The value lives in `Info.dat`
(`_noteJumpMovementSpeed`), not in the `.dat` file - packaging code must read it from the info.

**Bomb flood regression, seed-specific.** Numb Hard at the default seed produced 32 bombs packed
into the first 5.6 seconds, four at identical timestamps every half second - eight simultaneous
bombs per beat, unavoidable. Three other seeds produced zero bombs at the same star value, so this
is a rare sampling failure that survives 1.1's "no bomb floods" fix rather than a systemic problem.
Worth one upstream issue report with the reproducing seed. Not a blocker for playtesting.

**Dead zones still appear at low star values.** On My Knees 1.1 at stars 4.5 through 9.5 shows
gaps from 16 s to 32.5 s with coverage 93-100%. Numb stays at 98% throughout. Dead-zone risk is
song-dependent, and On My Knees has long quiet passages that the model declines to map.

Delivered: `~/Downloads/bsgen-Numb-1.1-defaults-ladder.zip` and
`~/Downloads/bsgen-OnMyKnees-1.1-defaults-ladder.zip`, both replacing the stale 1.0 candidates.

## bsgen 1.5.3 + GPU benchmark (2026-11-27)

Merged upstream 1.1.0 -> 1.5.3 (17 commits). One conflict, `.gitignore` only (kept both sides).
Upgraded fork pushed as `c3f0487`. Versioned models now come from HF revision `v1.5`
(`BSGEN_MODELS` env var can point at a local folder).

### GPU is a step change, and it is a quality input

Ran on cookie: RTX 3080, 10 GB VRAM, CUDA 13.0 driver, torch 2.6.0+cu124, Python 3.12.

| Song | Wall clock, full 5-difficulty ladder |
|---|---|
| On My Knees | 1:30 |
| Numb | 0:25 |

Compare CPU: roughly 2-4 minutes PER DIFFICULTY, so 10-20 minutes per ladder. The GPU
advantage is far larger than the core-count ratio suggests, because `--parallel` puts all
five difficulties on the device at once and `tries` becomes 3 instead of 1.

`tries` matters for output, not just speed. Upstream 1.2.4: no-GPU "makes one try instead of
three, so maps come much sooner but can land further under the stars asked." So the CPU path
is the degraded path, and the compute class belongs in any cache identity.

### Calibration: the one-tier-hot problem is measurable, not just a feeling

1.5.3 prints a self-estimate per difficulty. Contrast "made at" (the star value requested)
with "estimated from the notes" (what the model thinks it produced), and the gap is 1.0-1.8
stars on every low tier:

| Song | Tier | Made at | Model estimates |
|---|---|---|---|
| OMK | Easy | 1.2 | **2.4** |
| OMK | Normal | 2.2 | **2.7** |
| OMK | Hard | 3.2 | 3.2 |
| OMK | Expert | 4.2 | **5.0** |
| OMK | ExpertPlus | 5.2 | 5.1 |
| Numb | Easy | 1.2 | **3.0** |
| Numb | Normal | 2.2 | **3.2** |
| Numb | Hard | 3.2 | 3.4 |
| Numb | Expert | 4.2 | **5.1** |
| Numb | ExpertPlus | 5.2 | 4.7 |

The requested 2-star "Easy" comes out at a self-estimated 2.4-3.0 stars. That is exactly the
playtest complaint: Easy plays like Normal. The deficit is largest at the bottom of the
ladder, which is the end AeroBeat cares about most.

Two consequences worth holding onto:
- The generator does not reliably hit low star targets. A lower `--stars` value is not
  automatically the fix; lower bands may simply be outside what the model can produce.
- `estimated from the notes` is a Beat Saber star estimate, NOT an AeroBeat difficulty
  measurement. It is a useful diagnostic but it cannot be the acceptance oracle for an
  AeroBeat tier. See the converter numbers below for the real one.

### Converter results (AeroBeat's own `measure-chart.mjs`)

All 10 charts convert cleanly, no intake errors. Guard share rises monotonically with tier in
both songs, which is a proxy for how much of the challenge is guard-holding rather than
punching:

| Song-Tier | Source notes | Punches | Guards | Guard % | Obstacles |
|---|---|---|---|---|---|
| omk-Easy | 333 | 250 | 24 | 9% | 8 |
| numb-Easy | 261 | 193 | 18 | 9% | 4 |
| omk-Normal | 516 | 281 | 70 | 20% | 8 |
| numb-Normal | 388 | 195 | 47 | 19% | 6 |
| omk-Hard | 596 | 288 | 88 | 23% | 7 |
| numb-Hard | 494 | 222 | 64 | 22% | 2 |
| omk-Expert | 792 | 323 | 119 | 27% | 2 |
| numb-Expert | 603 | 219 | 99 | 31% | 4 |
| omk-ExpertPlus | 825 | 315 | 139 | 31% | 7 |
| numb-ExpertPlus | 677 | 238 | 131 | 36% | 4 |

Easy charts land at 9% guards versus 31-36% at ExpertPlus. If Easy still plays hot, the lever
is more likely the punch density and pattern difficulty than guard volume.

### Deliverables

- `~/Downloads/bsgen-OMK-1.5.3-defaults.zip` - 5,970,800 B,
  sha256 `8ba865f682f5a8905eb84bce2a0e038fe3a94a7d67e092602c212818c9c0d625`
- `~/Downloads/bsgen-Numb-1.5.3-defaults.zip` - 3,497,705 B,
  sha256 `2046f48eedd3a7aca20bc11047af3fc7c928c6994a9057edef4719d722bb0eaf`
- Both copied to glitch `C:\Users\derrick\Downloads` and hash-verified there.

Generated at pure defaults with `--stars 2 3 4 5 6 --seed 42`. Chart format is v2.6.0 with
Info v2.1.0, NJS per difficulty in `Info.dat` (11.0 / 13.0 / 14.5 / 15.5 / 16.0).

### Operational notes for a future service

- `--out` is the only output path and it defaults INSIDE the repo. A read-only checkout
  needs an explicit absolute `--out`.
- python3.14 on cookie cannot build a torch wheel that has CUDA; used python3.12.
- pip-installed torch needs `pillow` added separately - `bsgen.artwork` imports PIL at module
  load and the failure is at import time, not at use.
- `aerobeat-web-content-authoring` now has its own `node_modules`; `measure-chart.mjs` cannot
  run from `aerobeat-web-assembly`'s install because the authoring package resolves its own
  `@aerobeat/web-hash` relative to its source directory.

### Packaging defect and fix (2026-11-28)

The first delivery of the 1.5.3 packages failed AeroBeat import with
"Info.dat hash input path is absent from archive". Two separate mistakes, both mine:

1. The zip had a wrapping directory (`OMK-bsgen-1.5.3-defaults/Info.dat`). `Info.dat`
   references bare filenames (`_beatmapFilename: "EasyStandard.dat"`, `_songFilename`), and
   `resolveArchivePath` in `aerobeat-web-vendor-beatsaver/src/archive.js` matches the
   normalized requested path against archive entry paths exactly. A wrapping folder makes
   every referenced path miss. Files must sit at the ARCHIVE ROOT, not in a subdirectory.
2. `cover.jpg` was stripped for tidiness. `Info.dat` declares `_coverImageFilename: "cover.jpg"`
   and intake resolves it unconditionally, so a missing cover is a hard failure with a
   different message ("Info.dat cover path is absent from archive"). Keep `cover.jpg`.

Correct zip shape: `zip -rq <name>.zip .` from inside the song directory, so entries are
`Info.dat`, `cover.jpg`, `song.egg`, `*Standard.dat` with no leading path component.

Validation command used (this IS the real intake gate, not a JSON shape check):

```
cd ~/.dsh/projects/aerobeat/aerobeat-web-vendor-beatsaver
node check-archive.mjs <path to zip>
```

Expect `OK` plus `songName`, `audioPath: song.egg`, `coverPath: cover.jpg`, `infoPath: Info.dat`,
and all five difficulties. Both 2026-11-28 packages pass.

Note the dependency gotcha: `aerobeat-web-vendor-beatsaver` needs its own `npm install`, and the
helper script must live inside that package so its relative `./src/archive.js` import resolves.

Corrected deliverables:
- `bsgen-OMK-1.5.3-defaults.zip` - 7,240,211 B, sha256 `c1a0d2e8522f8f8fb172e1014d9f0c1f0c7ee30b1350aad1769fd0b4573c9181`
- `bsgen-Numb-1.5.3-defaults.zip` - sha256 `8a516c6ce74272328d9339e11818ce748555ad3617ac9718e07eeddb69b034b8`
- Both on pico `~/Downloads` and glitch `C:\Users\derrick\Downloads`, hash-verified both ends.

Lesson for the service: the intake validator is the acceptance oracle for a package. A JSON
schema check alone passes archives that intake rejects.
