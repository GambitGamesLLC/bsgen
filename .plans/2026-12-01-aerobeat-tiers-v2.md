# AeroBeat tiers v2: daily playlist, paid library, playlist archive

Status: **decisions made 2026-12-01; the "Recommended" design and the curation pipeline
need Derrick's approval before slices 2+.** Slice 1 is live and stays live. Owner: Pico
(Task Lead under the AeroBeat Coordinator). Supersedes the tiers section of
`2026-11-29-aerobeat-athlete-accounts-and-tiers.md`.

## Summary

- **Guests and free athletes** play the daily playlist that AeroBeat makes. They cannot
  pick other songs.
- **Paid athletes:**
  - keep a personal library on their AeroBeat account and can add up to 12 newly chosen
    songs a day;
  - can play every playlist AeroBeat has ever made (the full archive);
  - get three playlists picked for them from that archive: **Recommended**, **High BPM**
    and **New To You**.
- **The daily cap counts new songs**, whether or not their charts are already made. Replays
  and songs played from AeroBeat playlists never count.
- **Every number is a server setting:** caps, playlist sizes, release time, and whether the
  daily exists.
- **Playlists are made by an automatic pipeline.** An agent reviews each batch before
  release at first, then the pipeline runs on its own with spot checks.
- **Cost stays low.** Playlist charts are made on the Sparks overnight, before release. Only
  paid athletes' new picks of uncached songs use AWS GPUs.

## Decisions (Derrick, 2026-12-01)

1. Guests and free athletes get the daily playlist.
2. Paid athletes get a personal library (up to 12 new songs a day) and the full playlist
   archive.
3. Slice 1 stays live.
4. The three personal playlists are chosen from the archive of AeroBeat-made playlists, not
   built song by song: Recommended, High BPM, New To You. How Recommended is chosen is
   still open (options below).
5. Curation is automatic, with agent oversight for the first batches (pipeline below).

## Data model

| Record | Where | Fields |
|---|---|---|
| Settings | `aerobeat-meta`, `settings` | key → value; defaults in code |
| Library entry (first pick) | `aerobeat-meta`, `pick#<athlete>#<song>` | added at, via (`pick`, `playlist`) |
| Daily count | `aerobeat-meta`, `count#<athlete>#<UTC date>` | counted picks today (expires after 3 days) |
| Playlist | `aerobeat-meta`, `playlist#<id>` | title, songs (ordered), BPM range, tags, release date, kind (`daily`), status (`draft`, `approved`, `released`, `rejected`), review log id |
| Daily schedule | `aerobeat-meta`, `daily#<date>` | playlist id |
| Play history | `aerobeat-meta`, `played#<athlete>#<playlist>` | first and last played (feeds New To You) |
| Athlete | `aerobeat-athletes` (exists) | tier, identities, billing ref |
| Chart | `aerobeat-catalog` (exists) | adds `audioCheckedAt`, `audioAvailable` |

Default settings: free 0 new songs a day, paid 12, admin unlimited; daily on, 8 songs,
released at 05:00 UTC (midnight ET); personal playlists refresh daily.

## API

| Route | Who | What |
|---|---|---|
| `POST /v1/picks` | signed in | Add a song to the library. A first pick counts unless it comes from an AeroBeat playlist the athlete can play. Queues generation if needed. **(live)** |
| `GET /v1/picks/today` | signed in | `{cap, used, left}` **(live)** |
| `GET /v1/library` | signed in | The athlete's library. |
| `GET /v1/playlists/daily` | anyone | Today's daily. |
| `GET /v1/playlists` | paid | The archive: every released playlist, newest first, paged. |
| `GET /v1/playlists/:id` | paid (or today's daily) | One playlist. |
| `GET /v1/playlists/mine` | paid | Recommended, High BPM, New To You. |
| `POST /v1/playlists/:id/played` | signed in | Record a play (for New To You and Recommended). |
| `GET /v1/maps/.../package` | entitled | Download needs a library entry, today's daily, or an archive playlist for paid. **(live)** |
| `GET/PUT /v1/admin/settings` | admin | **(live)** |
| `GET /v1/admin/playlists?status=draft`, `POST /v1/admin/playlists/:id/{approve,reject,swap}` | admin or review agent | Curation review. |

## The three personal playlists (from the archive)

- **High BPM:** the released playlist with the highest median BPM that the athlete has not
  played in the last 14 days.
- **New To You:** the newest released playlist the athlete has never played.
- **Recommended:** to be chosen. The options:

| Option | How it picks | Good | Weak |
|---|---|---|---|
| **A. Taste overlap** (recommended to start) | Score each archive playlist by how much its BeatSaver tags/genres and BPM range overlap with the athlete's library and plays. Highest unplayed-recently score wins. | Works from day one with one athlete; easy to explain ("because you like EDM"); cheap. | Can keep suggesting the same style; tags on BeatSaver are uneven. |
| **B. Athletes like you** | Find athletes whose libraries overlap most with this one; recommend the playlists they played most. | Finds surprises; improves as the game grows. | Needs many active athletes before it works; falls back to A until then. |
| **C. Fresh + popular mix** | Alternate between the newest playlists and the most-played playlists overall. | Simplest; always reasonable. | Not personal at all. |

Recommendation: **A now, with C as a fallback for athletes with an empty library. Add B
later**, once there are enough athletes for it to work.

## Curation pipeline (automatic, agent-reviewed at first)

Runs weekly. It makes the next 7 daily playlists, and through them the archive.

**Stages (script `ops/curate-week.mjs`):**
1. **Select:** draft 7 playlists of `daily.size` songs from the BeatSaver catalog snapshot.
   - Popularity-weighted.
   - A spread of BPM and length on each day.
   - Genre variety.
   - No song used in the last 12 weeks.
2. **Check audio:** BeatSaver map still downloadable; YouTube video still playable (checked
   via the home mirror). Failing songs are replaced from the next candidates.
3. **Generate:** queue uncached songs at backfill priority; the Sparks make them in the
   nightly window.
4. **Verify charts:** every song has a stored chart for this bsgen version, the converted
   package passes AeroBeat's validator, and all 5 difficulties exist.
5. **Draft ready:** each playlist is stored with status `draft` plus a check report.
6. **Review** (below), then **release**: status `approved`. At its release time the daily
   schedule points to it, and it joins the archive.

**Agent review (every batch at first, then 1 batch in 4 as a spot check):**
- A review agent gets the check report and can play each package headlessly.
- Checklist per playlist:
  - all charts generated and valid (from stage 4);
  - audio available now;
  - a sensible mix: BPM spread, no two songs by the same artist, no novelty or meme maps,
    no explicit titles or covers, lengths add up to a 20–40 minute workout;
  - the first song is a gentle warm-up and the last is not the hardest.
- The agent approves, rejects (with a reason), or swaps a song for one from the candidate
  list. A swap re-runs stages 2–4 for that song.

**What blocks a release:**
- any song without a valid chart or available audio;
- a playlist still in `draft` 12 hours before release;
- a rejected playlist with no approved replacement.

When a release is blocked, that day falls back to the most recent unplayed approved archive
playlist, and the admin gets an alert.

**Logging:** every stage writes a curation-run record with run id, inputs, choices,
replacements and reasons, the review verdict, the reviewer (agent session or human), and
timings. It is kept with the playlist (`aerobeat-meta`) and summarised to the Coordinator
each week.

**Switching to automatic:** after 4 consecutive weekly batches with no agent rejections,
review drops to spot checks (setting `curation.reviewEvery = 4`). Derrick can set it back
at any time.

## How the app shows locked features

The game reads `GET /v1/me` and `GET /v1/picks/today`:
- **Guests and free:** today's daily. The library, archive and personal playlists are
  visible but locked, each with a Premium badge and a Subscribe button.
- **Paid:** everything, with "N new songs left today" by search. At the cap, new songs say
  "Available tomorrow", but the library and all playlists still play.

## Migration

- Existing accounts and tiers carry over unchanged. Libraries start empty at launch.
- Stripe is unchanged: one paid plan at $5/month. Several paid levels would later mean one
  Stripe price per tier name, each with its own cap setting.

## Test plan (real journeys on the deployed API)

1. **Picks (slice 1, passed live 2026-11-30):**
   - free refused outside the daily;
   - a paid athlete's first picks count, even cached;
   - a replay is free;
   - the cap returns 429;
   - a settings change applies at once;
   - a download needs an entitlement.
2. **Pipeline:**
   - run curation for a test week;
   - the drafts appear;
   - the review agent approves one and rejects one;
   - the swap re-checks;
   - the approved one releases at its time;
   - a blocked day falls back.
3. **Archive and daily:**
   - a guest plays today's daily;
   - a free athlete cannot open the archive;
   - a paid athlete can;
   - playlist songs don't count toward the cap.
4. **Personal playlists:**
   - a paid test athlete with plays gets all three;
   - New To You excludes played playlists;
   - High BPM has the highest-BPM eligible playlist;
   - Recommended follows the chosen option.
5. **App:** the game's own end-to-end test once its UI exists.

## Slices and effort

| # | Slice | Effort | State |
|---|---|---|---|
| 1 | Picks counting, settings, download entitlement | 0.5 day | **live** |
| 2 | Playlist store, daily + archive endpoints, play history | 1 day | after approval |
| 3 | Curation pipeline stages 1–5 + release + fallback | 1.5 days | after approval |
| 4 | Agent review step + admin review routes + logging | 1 day | after approval |
| 5 | Personal playlists (High BPM, New To You, Recommended option A + C fallback) | 1 day | after approval |
| 6 | Docs and the API contract for the game team | 0.25 day | after approval |

## Open questions for Derrick

1. Recommended: start with **A (taste overlap) plus C as the fallback**, adding B later?
2. Is the review checklist right? Is a 20–40 minute daily length right?
3. Switch to spot checks after 4 clean weeks?

## Later (plan only)

- Paid athletes suggest songs, or vote among pre-chosen options, for upcoming playlists.
- Recommended option B once there are enough athletes.
