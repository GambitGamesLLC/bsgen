# AeroBeat tiers v2: daily playlist, paid library, playlist archive

Status: **APPROVED 2026-12-01 (round 3). Executing slices 2+.** Slice 1 is live.

Round 3 answers (Derrick): group name **For You**; stats designed as a general **athlete
activity profile** (plays, songs, durations, mode, input type, scores; calories later;
popularity is its first consumer; leaderboards, fitness tracking, habit rewards later);
IGDB + TMDB approved (Derrick creates accounts); US holidays first; Derrick approves the
first 4 batches; **no YouTube curation budget** (only the existing mirror/account rate
limits); daily is **about 20 minutes (3–4 songs)**; stay one month ahead. Owner: Pico (Task
Lead under the AeroBeat Coordinator). Supersedes the tiers section of
`2026-11-29-aerobeat-athlete-accounts-and-tiers.md`.

## Summary

- **Guests and free athletes** play the daily playlist. They cannot pick other songs.
- **Paid athletes:**
  - keep a personal library and can add up to 12 newly chosen songs a day;
  - can play every playlist AeroBeat has made;
  - get a personal group of three playlists: **Recommended**, **Popular** and
    **New To You**.
- **The daily cap counts new songs**, cached or not. Replays and AeroBeat playlist songs
  are free.
- **Every number is a server setting.**
- **Playlists are curated by agents.**
  - A curator Task Lead plans themes from real-world events (holidays, game, movie and
    book releases).
  - Scripts do the mechanical checks.
  - A separate reviewer Task Lead tests every playlist in the real game before release.
  - Derrick checks early batches himself.
  - A watchdog keeps both Leads a month ahead.
- **Cost stays low.** Playlist charts are made on the Sparks overnight, weeks ahead. Only
  paid athletes' new picks of uncached songs use AWS GPUs.

## Decisions (Derrick, 2026-12-01)

1. Guests and free athletes get the daily playlist.
2. Paid: a library (12 new songs a day) and the full playlist archive.
3. Slice 1 stays live.
4. Three personal playlists, chosen from the archive: Recommended (taste overlap), Popular
   (what athletes choose; random pick from the top 25), New To You (newest unplayed).
5. The group needs a name other than "Recommended".
6. Curation is agent-led and themed from real-world context, with scripts for checks.
7. A curator Lead and a separate adversarial reviewer Lead, with real-game end-to-end
   tests. Derrick checks early batches. A watchdog runs things once proven.
8. Stay one month of playlists ahead.

## Name for the group of three (choose one)

| Option | Feel |
|---|---|
| **For You** (my pick) | Short, familiar from music apps, fits a small tab or button. |
| **Your Mixes** | Warmer and musical; suggests they change over time. |
| **Picked For You** | The most explicit; a bit long for a VR menu button. |

## Data model

| Record | Where | Fields |
|---|---|---|
| Settings | `aerobeat-meta`, `settings` | key → value; defaults in code |
| Library entry (first pick) | `aerobeat-meta`, `pick#<athlete>#<song>` | added at, via (`pick`, `playlist`) |
| Daily count | `aerobeat-meta`, `count#<athlete>#<UTC date>` | counted picks today |
| Playlist | `aerobeat-meta`, `playlist#<id>` | title, theme, songs, BPM range, tags, release date, status, curator and reviewer session ids, review log |
| Calendar slot | `aerobeat-meta`, `daily#<date>` | playlist id, status |
| Activity event | `aerobeat-activity` (new table; key athlete, sort time#id) | kind (`song_play`, `playlist_play`, later `workout`, `reward`), song, playlist, started/ended, duration, mode (flow/boxing), input (webcam/vr/…), difficulty, score fields, optional calories; schema version |
| Popularity | `aerobeat-meta`, `pop#<window>#<playlist>` | plays, unique athletes, picks; rebuilt nightly |
| Theme calendar | `aerobeat-meta`, `theme#<date>` | event, region, source, proposed by |
| Chart | `aerobeat-catalog` (exists) | adds `audioCheckedAt`, `audioAvailable` |

## API

| Route | Who | What |
|---|---|---|
| `POST /v1/picks` | signed in | Add a song to the library. **(live)** |
| `GET /v1/picks/today` | signed in | `{cap, used, left}` **(live)** |
| `GET /v1/library` | signed in | The athlete's library. |
| `GET /v1/playlists/daily` | anyone | Today's daily. |
| `GET /v1/playlists` | paid | The archive, newest first, paged. |
| `GET /v1/playlists/:id` | paid (or today's daily) | One playlist. |
| `GET /v1/playlists/mine` | paid | The group of three. |
| `POST /v1/plays` | signed in | Record a playlist or song play (start and finish). |
| `GET /v1/stats/popular?window=30d` | paid | Top archive playlists and songs by unique athletes. |
| `GET /v1/admin/stats` | admin | Totals: plays, athletes, top items, cap usage. |
| `GET /v1/maps/.../package` | entitled | **(live)** |
| `GET/PUT /v1/admin/settings` | admin | **(live)** |
| `/v1/admin/playlists...`, `/v1/admin/calendar...` | admin and Leads | Curation and review (below). |

**Athlete stats:**
- **Plays:** the game calls `POST /v1/plays` when a playlist or song starts and when it
  finishes. Each call writes one row to `aerobeat-plays`.
- **Popularity:** a nightly job counts unique athletes per playlist and song over 7 and 30
  days and writes the `pop#` items. Popular reads those, so no scan runs per request.
- **Privacy:** these are only counts. Nothing about other athletes is shown except
  aggregates. The privacy policy needs one added line about play history; I'll draft it in
  slice 6.

## The personal group of three

- **Recommended:** scores archive playlists by overlap with the athlete's library and
  plays. It counts genre/tag matches (BeatSaver tags), BPM range and shared artists (song
  author, where known). Highest unplayed-in-14-days wins. With an empty library it falls
  back to Popular.
- **Popular:** a random pick from the top 25 archive playlists by unique athletes over 30
  days, excluding ones played in the last 14 days. It changes daily. Before there are
  enough plays, the newest playlists stand in.
- **New To You:** the newest released playlist the athlete has never played.

## Curation: agent-led, a month ahead

**Roles:**
- **Curator Task Lead:**
  - plans themes and picks songs;
  - runs the check scripts;
  - submits a playlist for review.
- **Reviewer Task Lead:** a separate session, adversarial on purpose.
  - Re-runs the checks independently.
  - Plays each playlist end to end in the real AeroBeat game, using the game's own
    end-to-end runner against the deployed site and a real package download.
  - Approves or sends it back with reasons.
  - Can't edit playlists, only judge them.
- **Derrick (early on):** sees each reviewed batch and approves or rejects it before it is
  scheduled. After a set number of clean batches (a setting, default 4), his step becomes
  optional and is skipped unless he asks.
- **Watchdog:** a scheduled check. It confirms the calendar buffer, that both Leads have
  done their work on time, and that review evidence exists for every scheduled playlist.
  It alerts the AeroBeat Coordinator, and Derrick if the buffer is critical.

**Theme planning (curator, monthly):**
- **Holidays:** a public-holiday source for the US first (a Nager.Date-style API), plus a
  short hand list for observances (Halloween, Valentine's, New Year). Other regions later,
  from a setting.
- **Releases:**
  - games, from IGDB release dates (Twitch API credentials needed);
  - movies, from TMDB upcoming releases (an API key needed);
  - books, from a short curator-maintained list, since book release data is weak.
- The curator writes `theme#` items for the next 5 weeks. For example: "Christmas mix",
  "Florida mix" for the GTA VI launch week, "Hunger Games" or "Dune" for release weeks,
  and plain genre days in between.
- Licensing posture: themes name events, never use their art or logos. Playlist titles
  stay generic ("Vice City Nights", not a trademark).

**Song sourcing:**
- **BeatSaver catalog:** the default source. It has tags, BPM and song author, and its maps
  carry their own audio.
- **YouTube:** only for recent or topical songs that BeatSaver doesn't have.
  - Fetched through the home-network mirror.
  - Limited only by the existing hourly rate limits that protect the mirror and the
    YouTube account; no separate curation quota (~120 songs a month total).
  - Same rules as athlete requests: charts only, no audio stored on AWS. The game fetches
    the audio itself.
  - A YouTube song is kept only if the mirror's availability check passes on the day
    before release.

**Mechanical checks (script, run by both Leads):**
- every chart is generated and valid (all 5 difficulties);
- audio is available;
- BPM spread, no repeated artist in a playlist, length 15–25 minutes (3–4 songs), warm-up first, the
  hardest song not last;
- no song repeated within 12 weeks;
- no explicit titles or covers (word list plus BeatSaver NSFW flag).

**Calendar and buffer:**
- **Target:** 30 days of approved daily playlists ahead of today.
- **Monthly:** the curator plans themes for days 31–60 and builds them.
- **Weekly top-up:** keeps the buffer at 30 or more.
- **Charts:** the Sparks make them in the nightly windows, weeks before they're needed.
- **Watchdog alerts:**
  - fewer than 21 days approved: warn the Coordinator;
  - fewer than 14 days: alert Derrick;
  - fewer than 7 days: emergency. Re-run approved archive playlists as fallbacks until it
    recovers.
- A blocked or rejected slot never goes out empty: the day falls back to an approved,
  least-recently-played archive playlist.

**Hand-off (curator → reviewer → release):**
1. The curator sets the playlist to `submitted` with its check report and a note on the
   theme and its choices.
2. The reviewer is woken (peer message), re-checks, runs the game end-to-end test, and
   sets `approved` or `changes_requested` with evidence: test output, screenshot, and
   which songs failed and why.
3. `changes_requested` goes back to the curator. Three round trips on one playlist means
   the watchdog flags it for a human.
4. Early on, approved batches wait for Derrick (`derrick_pending`). After that they are
   `scheduled`, and at release time `released` (into the archive).
5. Every transition is logged with who did it, when, and the evidence link.

## How the app shows locked features

- **Guests and free athletes:** today's daily. The library, archive and the group of three
  are visible but locked, each with a Premium badge and a Subscribe button.
- **Paid athletes:** everything, with "N new songs left today" by search. At the cap, new
  songs say "Available tomorrow".

## Migration

- Accounts and tiers carry over unchanged. Libraries and play history start at launch.
- Stripe is unchanged: one paid plan at $5/month.

## Test plan (real journeys on the deployed API and game)

1. **Picks:** passed live 2026-11-30.
2. **Archive and daily:**
   - a guest plays the daily;
   - a free athlete is locked out of the archive;
   - a paid athlete can open it;
   - playlist songs don't count toward the cap.
3. **Plays and stats:**
   - plays recorded;
   - the nightly job counts them;
   - Popular returns one of the top 25.
4. **The group of three:** a paid test athlete gets all three; each follows its rule.
5. **Curation flow:**
   - the curator submits a test playlist;
   - the reviewer rejects one with evidence, then approves the fixed one;
   - the Derrick step holds the batch;
   - release puts it in the archive;
   - the watchdog alerts when the buffer is lowered in a test calendar.
6. **App:** the game's own end-to-end test once its UI exists.

## Slices and effort

| # | Slice | Effort | State |
|---|---|---|---|
| 1 | Picks counting, settings, download entitlement | 0.5 day | **live** |
| 2 | Playlist store, daily and archive endpoints, calendar | 1 day | after approval |
| 3 | Plays, stats job, the group of three | 1.5 days | after approval |
| 4 | Check scripts, review routes, hand-off states, logging | 1 day | after approval |
| 5 | Theme sources (holidays, IGDB, TMDB), curator and reviewer Lead set-up, watchdog | 1.5 days | after approval; needs API keys |
| 6 | First month of playlists (curated, reviewed, Derrick-checked) | 2 days of agent time | after 2–5 |
| 7 | Docs, game API contract, privacy-policy line | 0.5 day | after approval |

## Open questions for Derrick

1. **Name for the group of three:** For You, Your Mixes, or Picked For You?
2. **Theme data:** may I use IGDB (needs a Twitch developer app) and TMDB (needs a free
   API key)? You create both accounts, like the AWS key.
3. **Regions:** US holidays only at first?
4. **Your checks:** for how many batches do you want to check personally (default 4)?
5. **YouTube curation budget:** 20 songs a week?

## Later (plan only)

- Paid athletes suggest songs, or vote among pre-chosen options, for upcoming playlists.
- Recommended using "athletes like you", once there are enough athletes.
