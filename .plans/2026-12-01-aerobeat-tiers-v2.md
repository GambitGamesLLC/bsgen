# AeroBeat tiers v2: daily playlist, picks-based limits, recommendations

Status: **draft for Derrick's approval** (written 2026-11-30 night). Owner: Pico (Task Lead
under the AeroBeat Coordinator). Supersedes the tiers section of
`2026-11-29-aerobeat-athlete-accounts-and-tiers.md` and the shorter
`2026-11-30-aerobeat-tier-rework.md`.

## Summary

- **Free athletes** play a daily playlist that we choose and generate ahead of time. They
  cannot pick arbitrary songs.
- **Paid athletes** can search and pick any song, keep a library, replay past daily
  playlists, and get three playlists recommended from songs we already have.
- **The paid limit counts new songs an athlete picks**, whether or not we already have
  charts for them. Replays and playlist songs are free. Default 12 a day.
- **Every number is a server setting** (caps, playlist sizes, release time, whether the daily
  exists), changeable by an admin without a deploy.
- **Weekly curation is a script, not an AI agent**: deterministic, cheap, testable. An
  agent review step can be added later if you want an editorial touch.
- **Cost stays low**: daily and recommended songs come from the cache or are generated on
  the Sparks overnight before release; only paid picks of uncached songs use AWS GPUs.

**Disclosure:** slice 1 below (picks counting, settings, download entitlement) was already
built and deployed tonight, before the "plan first" instruction reached me. It is live and
tested (results under slice 1). No athlete is affected yet because the game does not call
the API. If you'd rather it not be live until approved, it is one redeploy to roll back.

## Data model

| Record | Where | Fields |
|---|---|---|
| Settings | `aerobeat-meta`, item `settings` | key → value; defaults in code (below) |
| First pick | `aerobeat-meta`, `pick#<athlete>#<song>` | first picked at, via (`pick`, `daily`, `recommended`) |
| Daily count | `aerobeat-meta`, `count#<athlete>#<UTC date>` | counted picks today (expires after 3 days) |
| Daily playlist | `aerobeat-meta`, `daily#<date>` | ordered songs, release time, curation run id |
| Recommendations | `aerobeat-meta`, `rec#<athlete>#<date>` | 3 playlists × N songs, built from |
| Athlete | `aerobeat-athletes` (exists) | tier, identities, billing ref |
| Chart | `aerobeat-catalog` (exists) | adds `audioCheckedAt`, `audioAvailable` |

A song key is `provider:id`, for example `beatsaver:562b2`.

Default settings: free 0 picks a day, paid 12, admin unlimited; daily on, 8 songs,
released 05:00 UTC; 3 recommended playlists of 10; YouTube 10 an hour for paid.

## API

| Route | Who | What |
|---|---|---|
| `POST /v1/picks {provider, mapId, via?}` | signed in | Choose a song. A first pick counts unless `via` is a playlist that really contains it. Queues generation if the chart is not cached. 429 at the cap; 403 for free outside the daily. |
| `GET /v1/picks/today` | signed in | `{cap, used, left}` for the "N songs left today" display. |
| `GET /v1/playlists/daily[?date=]` | anyone | Today's (or a past date's) daily. Past dates are paid only. |
| `GET /v1/playlists/recommended` | paid | Three playlists for this athlete. |
| `GET /v1/library` | signed in | Songs this athlete has picked. |
| `GET /v1/maps/.../package` | entitled | Download needs a pick, today's daily, or the athlete's recommendations. |
| `GET/PUT /v1/admin/settings` | admin | Read or change settings (reason required). |
| `POST /v1/requests` | — | Kept as an alias of `/v1/picks` for compatibility. |

## Weekly curation (recommend: a script)

A script, run weekly by a scheduled job (EventBridge → a small Lambda, or the Spark
nightly runner). It picks the next week's 7 daily playlists:
1. Candidates come from the BeatSaver catalog snapshot: popular, non-NSFW, 1–8 minutes,
   and not used in the last 12 weeks.
2. Each day gets a spread of BPM and length, plus a genre variety rule.
3. The audio-availability check (below) runs on every candidate.
4. Uncached songs are queued at backfill priority, so the Sparks generate them in the
   nights before release. If a song still isn't ready at release, it is swapped for a
   cached one.

**Why not an agent:** the rules are clear and the result has to be repeatable and cheap.
An agent could later review the script's draft and swap songs for taste. That review is
optional and costs only one agent run a week.

## Recommendations

- Built daily per paid athlete, from their picks: genre/tag profile (BeatSaver tags), BPM
  range, length and difficulty.
- Candidates are **cached charts only**, so recommendations never cost GPU time. Songs the
  athlete already picked are excluded.
- **Audio-availability check:**
  - BeatSaver: a HEAD request on the map's download URL; the map is not deleted.
  - YouTube: a yt-dlp metadata check, run from the home-network mirror host.
  - Results are cached on the catalog row for 7 days. Unavailable songs are skipped and
    flagged for takedown review.
- Three playlists: "More like your favourites", "Turn it up" (higher BPM) and "Something
  new" (a nearby genre).

## How the app shows locked features

The game asks `GET /v1/me` and `GET /v1/picks/today` and then shows:
- **Free:** today's daily playlist. Search, library, past dailies and recommendations are
  visible but locked, each with a "Premium" badge and a Subscribe button.
- **Paid:** everything, with "N new songs left today" next to search. At the cap, search
  results show "Available tomorrow" but songs already picked still play.

The game's actual UI design belongs to the AeroBeat integration work. This plan only
fixes the API facts it uses.

## Migration

- **Existing accounts:** tiers carry over unchanged (`aerobeat-athletes`). There is no
  pick history to migrate; counting starts from launch day.
- **Stripe:** no change. Paid stays one plan at $5/month. If you later want several paid
  levels (for example 12 vs 30 picks a day), each level becomes a Stripe price that maps
  to a tier name with its own cap setting.
- **Testers on the `AEROBEAT-TESTER` code:** unaffected.

## Test plan (verification standard: real journeys on the deployed API)

Each slice ends with a script that drives the real API with real Cognito test users:

1. **Picks:**
   - a free athlete is refused outside the daily;
   - a paid athlete's first picks count, cached or not;
   - a replay is free;
   - the cap returns 429;
   - an admin settings change applies at once;
   - downloads need an entitlement.
2. **Daily:**
   - run curation on a test date;
   - the daily endpoint returns it;
   - a free athlete plays a daily song without it counting;
   - uncached daily songs get generated before release.
3. **Recommendations:**
   - a paid test athlete with picks gets 3 playlists, all cached and audio-checked;
   - picking from them is free;
   - a song with a dead source is excluded.
4. **App:** the game's own end-to-end test, once the UI exists.

## Slices and effort

| # | Slice | Effort | State |
|---|---|---|---|
| 1 | Picks counting, settings, download entitlement | 0.5 day | **done, live** |
| 2 | Daily playlist store + endpoint + curation script + schedule | 1 day | — |
| 3 | Audio-availability check (BeatSaver + YouTube) | 0.5 day | — |
| 4 | Recommendations + endpoint | 1 day | — |
| 5 | Library + past dailies endpoints | 0.5 day | — |
| 6 | Docs, API contract update for the game team | 0.25 day | — |

## Open questions for Derrick

1. **Daily size and release time:** 8 songs at 05:00 UTC (midnight ET)? Should guests (not
   signed in) get the daily too, or only free accounts?
2. **Paid cap:** 12 a day to start, within your 10–15?
3. **Past dailies:** how far back can paid athletes go (all, or the last 30 days)?
4. **Curation:** is a script now, with an optional agent review later, OK?
5. **Slice 1 is already live:** keep it live, or roll back until you approve?

## Later (plan only, not built)

- Paid athletes suggest songs, or vote among pre-chosen options, for upcoming dailies.
