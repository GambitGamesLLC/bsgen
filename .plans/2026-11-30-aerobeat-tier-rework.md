# AeroBeat tier rework: daily playlist, paid library, picks-based limits

Status: approved by Derrick 2026-11-30 (via AeroBeat Coordinator). Owner: Pico (Task Lead).
Updates: `2026-11-29-aerobeat-athlete-accounts-and-tiers.md` (tiers section superseded).

## Decisions (Derrick)

1. **Free tier:** the daily playlist. A weekly curation job picks the coming week's daily
   playlists and pre-generates their charts so they are cached before release. Later
   (plan only, not built): paid athletes suggest songs or vote among pre-chosen options.
2. **Paid tier:** search, library, past daily playlists, and 3 recommended playlists built
   from the cache around the athlete's taste. Songs whose audio is no longer available
   from its source are skipped, so every served chart has matching audio.
3. **Limit = new picks, not generations.** The first time an athlete picks a song counts,
   cached or not; replaying their own songs is free. Base paid tier: 10–15 new songs a day
   (default 12). Songs we serve in the daily and recommended playlists never count.
4. **Everything is a server setting, not code:** playlist sizes, rotation schedule,
   per-tier daily cap, whether the daily exists.

## Design

**Settings** (`SettingsStore` seam; DynamoDB `aerobeat-settings`, local JSON for tests;
admin `GET/PUT /v1/admin/settings`, reason required, audited). Defaults in code:
`tiers.free.dailyNewSongs=0`, `tiers.paid.dailyNewSongs=12`, `tiers.admin=unlimited`,
`daily.enabled=true`, `daily.size=8`, `daily.releaseHourUtc=5`, `recommended.count=3`,
`recommended.size=10`, `youtube.paidPerHour=10`.

**Picks** (`PickStore`: athleteId + song → first picked at, via). `POST /v1/picks
{provider, mapId, via?: "daily"|"recommended"}` is the one call the game makes when an
athlete chooses a song:
- already picked by this athlete → free, returns cached/queued state;
- `via` daily/recommended and the song really is in today's daily or that athlete's
  recommended set → free, recorded;
- otherwise → counts against `dailyNewSongs` (429 `quota_exhausted` when used up); free
  tier gets 403 outside served playlists;
- if not cached, the pick also queues generation (as `POST /v1/requests` does today).
`POST /v1/requests` stays as an alias for compatibility.

**Package access** requires an entitlement for signed-in athletes: today's daily
(everyone, guests too), the athlete's recommended sets, or a pick record. This is what
makes the cap real for cached songs.

**Weekly curation (proposal: a script, not an AI agent).** `ops/curate-week.mjs` runs
weekly (EventBridge-scheduled Lambda or the Spark nightly runner). It picks 7 × `daily.size`
songs from the BeatSaver catalog snapshot by popularity, genre spread, BPM/length range,
no repeats within N weeks, audio still available; writes `daily/<date>` playlist items; and
enqueues uncached ones at backfill priority so the Spark windows generate them during the
week before release. Deterministic, cheap, testable. An agent review step can be added
later if Derrick wants editorial taste.

**Recommendations.** From the athlete's picks: tag/genre and BPM profile → score cached
songs (catalog rows + BeatSaver tags), exclude already-picked, require audio available
(BeatSaver map still downloadable; YouTube video still playable via the mirror's check),
build `recommended.count` playlists of `recommended.size`, refreshed daily.

## Build order (each with a real end-to-end API test on the deployed API)

a. Settings + picks counting + package entitlement.
b. Weekly curation job + daily playlist endpoint (`GET /v1/playlists/daily`).
c. Recommendations (`GET /v1/playlists/recommended`) with the audio-availability check.

## Later (plan only)

Paid suggestions and votes on upcoming daily songs.
