# AeroBeat: Spark-first generation, AWS as overflow

Status: catch-up queue drained and all four Sparks handed back early; API/review publication and release support continue.

## RESUME — 2026-12-02 15:50 ET (supersedes older checkpoint below)

- Catalog4341. Queue4361done/75failed, zero queued/leased. All16workers self-idled after draining; checked all4hosts15:48: no node worker/generate.py, GPU only GRD176MiB each. Spark Center chip/session0c20067c informed handback. Removed owned23:25 delayed pkill shells from all4; deleted schedule13 so no late stop can hit others. Hourly schedule6revision43 now says no restart/refill without fresh need+Center window. No paid AWS instance running. Do not blindly retry terminal failures.
- Cookie mirror first full run completed15:05:3307maps,1988new/1319kept,0failures,23,148,152,316bytes. Internal path ~/aerobeat-mirror; Sunday03:17cron and weekly schedule14 remain. Workdrive still failed; no move/repair authorized.
- Root and immutable0.1.1 real-menu real-Cognito sign-in each4/4 passed on remote Spark Chromium, test users cleaned up. Website test fixesd6d17de pushed; Release/Coordinator informed. No remaining sign-in acceptance gap.
- Editable age backend deployed/tested: source202/202, live disposable-account15/15. Birthday corrections retain identity, enforce teen profile/notification rules, under13 removes account; bands logged, not birth year. Service checkpoint380fbe1; vendor live test954f6db.
- Playlist timeout fixed: parallel song checks; API8s per fetch/2attempts/20s shared resolve cap, worker defaults unchanged. No hashing/gate bypass. Source214/214,3consecutive realDec19/checks passed3.40/2.20/2.00s; normal Reviewer approval succeeded. Service5b268a1/vendor7e149b9 template53; evidencec8af6f8. Current guard after later approved playlists120+/120+ (latest SES deploy124/124); don't use historic counts as new measurements.
- Friends Lead owns SES changes: deployed service4456f95/vendor734a6bc per its report, ZIP fingerprint verified by that Lead, sender/guard124/124 healthy, emailOFF/SMSOFF. Keep active source/QA edits untouched. Original SMS registration guide now includes actual public963ad1d consent/code PNGs under vendor ops/sms-registration-evidence, compressed below400KB; commit8f5062e. Missing consent-screen policy links caveat retained until new public captures arrive. Friends Lead preparing follow-up links captures; don't claim old screenshots prove those links. Website privacy nonsharing clause198e13a published legal-only.
- 0.1.3birthday month/day + premium fixed difficulty plan approved but implementation HELD until explicit Release Lead lane-clear. Service plan .plans/2026-12-02-birthday-fixed-difficulty.md, commitsc46fb87..4bb4560; assembly Beadsd9af/t9rb. Free Automatic; premium fixed counts workouts/minutes/activity/streaks, never adaptive rating. No source implementation started. Friends/score clients aligned; preserve0.1.2freeze/QA.
- Pending publication: Theme-kit revised Winter/NY exact03807cc, ONLY those2folders plus their ignored MediaPipe runtimes. Explicit HOLD until Theme-kit GO after padding/mock smoke. Worktree .wt-review-pilots. No release tuple/global deletion. Old75f4d78 public suitesWinter28/28,NY27/27 passed before static freeze-clear.
- Other scoped publications completed: Aero/Aqua4folders+roothelper exact208575b15:35 after explicit static clearance; public file bytes verified, theme Lead owns actual public QA. HistoricalAero/Winter/NY/goldens untouched. Main assembly is heavily foreign-dirty/diverged; never pull/rebase/stash it. Own plan pushed through clean detached worktree then removed (fce36ee).
- HUD proposal exactfc125b9 folder-only published15:46;14public HTML/JS/CSS byte-matched; athlete score Lead owns actual public flows. Integration963ad1d published15:21 no rebuild, live integration-DFFb80pa.js; friends public SMS27/27+birthday/rights27/27 reported. Copyright helpb4f7144 published help-only. All approved playlist scheduling requests so far completed with fresh checks and exact reasons; newest Dec20/Jan7 guard120/120.
- No owned live shell/subagent jobs outstanding at this checkpoint. Await Theme-kit GO, revised SMS screenshots/SES handoff, release support requests; continue hourly cost checks and daily/weekly watchdogs. Never restart GPUs simply because old checkpoint below says active.

## RESUME — 2026-12-02 11:59 ET

Owner: bsgen/API Task Lead `session-6364dc40-67fe-4170-9abf-f676429d7b6c` on pico.
Repos: `/home/derrick/.dsh/projects/aerobeat/`. This checkpoint supersedes old hold text below.

### Immediate next steps

1. **Finish post-promotion sign-in check.** Release Lead says root, `/releases/0.1.1/`
   and `/review/latest/` are now version 0.1.1, assembly 44f69ea. Staging sign-in already
   passed 4/4 through the real Settings → Sign in button. Run
   `aerobeat-website/ops/e2e-release-signin.mjs <url>` for root and releases/0.1.1.
   Playwright resolves from web-content-authoring, not website: copy script temporarily
   there (existing `_rs.mjs` may remain), run under `flock -w 900 ../.browser.lock` with
   `AWS_PROFILE=aerobeat AWS=$HOME/.local/bin/aws`. Latest combined foreground run hit
   the harness 600-second timeout before output; no passing result recorded. Check
   whether waiting on browser lock before repeating. Do not bypass the shared lock.
   Use managed background jobs for long runs and collect them. Staging evidence was
   real hosted sign-in with a temporary Cognito user, cleaned up afterwards.
2. **Check cookie mirror completion.** SSH cookie; read `~/aerobeat-mirror/runs.jsonl`
   and `run.log`. First full run: 2163 maps; last observed 1319 map directories, 9 GB,
   still running at 11:43. Trial: 60 maps, 452 MB, no errors. Report actual total/growth.
3. **Keep Spark backfill supervised.** b/c/d each run four workers (resynced at 11:45
   to vendor-aws 67d583f to support My Music uploads). a is NOT granted yet: wait for
   Spark Center message after Release Lead's 14:00 freeze. All windows end 23:30 ET;
   script timers target 23:25; reminder schedule-13 checks stop at 23:28. Must verify
   no worker or generate.py and GPU only GRD, then report per Spark to Spark Center.

### Current state and approved scope

- Night 2 was missed: pico battery hibernation left session-local reminders overdue.
  Never claim session reminders wake a powered-down host. Old schedules 8/9/11 removed.
- Catch-up started Dec 2: d ~07:25, b ~08:08, c ~09:19; c returned for theme work at
  10:08 and resumed ~11:20. Latest catalog count 2508 at 11:48. Holiday/media batches
  run at priority 0.5 or 0.6 before bulk priority 0. AWS only takes priority >=1.
- One AWS g5 `i-06f2ec03a4c099c56` launched 11:42 for upload tests; check queued or
  leased priority>=1 work and idle shutdown. Do not stop legitimate athlete work.
- My Music Lead found old Spark code failing upload jobs. Current workers include
  upload provider; that Lead is rerunning its E2E. It may resync within approved window.
- Curator Reaping playlist `daily-2027-01-09-reaping`: all charts ready, submitted,
  waiting Reviewer. Derrick approved scheduling Jan 9 once review passes. Do not
  bypass review. Generic daily-2027-01-09 will be rejected by Curator.
- Scheduled Dec 2–16, 18, 21, 25. Latest guard 68/68 covers approved/pending/scheduled
  songs, NOT merely scheduled songs. New approvals arrive via Coordinator; /check
  first, then status transition, guard, confirmation. Do not schedule on failed check.

### Source changes and evidence

- Website b3fd9fe: shared `/auth/callback` completes PKCE, then forwards to same-origin
  path encoded in OAuth state. E2E forwarder 5/5 from latest and releases/0.1.0 using
  vendor directly; this did NOT prove those old builds' menu wiring.
- Cognito vendor 5730d85 adds `beginSignIn({returnPath})`; integration 246ec56 wires it.
  Website b502564: real menu sign-in staging E2E 4/4 on 0.1.1; press retries needed
  around bubble animation. Script produces `/tmp/release-signin.png` (reboot clears tmp).
- Vendor-aws ff4d6b3 adds upload provider; current main 67d583f at last resync.
- Catalog listing `/v1/catalog/maps?provider=beatsaver` deployed; mirror script in
  vendor-aws `ops/beatsaver-mirror.mjs` committed/pushed. Mirrors charted maps, skips
  metadata `nsfw`, sequential CDN downloads, batched metadata, 429 backoff, old zips kept.
  Popularity currently inherited from catalog/backfill selection, not an explicit
  independent popularity filter. Internal only, never serve mirrored audio.
- Cookie external project drive sdb1 FAILED 10:29 Dec 2: journal aborted, emergency
  shutdown, read/write I/O errors. Coordinator informed. Do not repair/remount it.
  Mirror instead uses cookie internal disk `~/aerobeat-mirror` (~389 GB free initially).
  Cron Sunday 03:17, script in bin/, logs run.log and runs.jsonl; weekly reminder
  schedule-14 checks age (<8 days), failures and growth. No AWS credentials on cookie.
- YouTube relay on spark-d CPU only, `~/aerobeat-audio/relay/`, must remain untouched
  by backfill sync/cleanup. URL→relay→AWS generation→package/audio verified for Rick
  Astley and fresh Gangnam Style. Chromium assembly/runtime validation passed for
  Rick's five difficulties; this is NOT evidence of a full timed gameplay/audio run.
  Requester pick-gated audio, 24h expiration. Fixed queue Scan pagination, relay
  jsRuntimes array/backoff, normalized URL pick keys. Do not overstate proof.
- API CORS includes PUT prefs, Cognito/CDNs/S3 allowed in review/root CSP via live
  CloudFront policies. Review policy v5 ID 601311d6-bcbf-4408-ae39-0a8db51e54b6.

### Publishing rules

- Design `/review/`: use clean sibling worktree (scripts need sibling repos), currently
  from release/0.1.1 44f69ea, NOT main if pins differ. publish-review.sh subfolder syncs
  leave integration and branch-published menu-layouts untouched. Remove own worktree.
- `/review/integration/`: build-integration-review.sh then publish-integration.sh,
  requested commit only. Last published 7b54b1a.
- `/review/menu-layouts/`: branch worktree aerobeat-web-assembly-menu-layouts; archive
  requested commit, sync ONLY design/menu-layouts with --delete. Last f8a1651,
  bundle index-BaI4KkHe.js, 85 files under shots. Do not overwrite with main content.
- Mirror and backfill heavy work stay remote; pico is battery-powered.

### Contacts (all local except Spark Center)

- Coordinator: session-43415b9f-d800-4133-977e-393b093a76a8
- Spark Center on **chip**: session-0c20067c-e726-47ae-b07c-ffe81bedf425
- Release: session-4c3a4f76-3b21-4ed8-8d63-f2aa8b810958
- Integration: session-4672642e-3b18-4eaa-b364-1df9269fb221
- Curator: session-f5bc11df-fc30-48c0-a0cd-70080c4f2dbe
- Reviewer: session-c1650448-f3df-4165-a84b-c87bb469e301
- VR: session-c19cd218-3f85-4a64-bfcb-ac617b1fc6bc
- My Music: session-71d8bc10-4bf4-41e3-b90f-b1b1e0cb8f53
- Layouts: session-81394790-6fbe-47f5-96ee-ccb07274e792
- Remix: session-123e9d6d-3c8a-4115-b432-decb4200c817

No new goal/peer creation: operate as assigned Lead. Protect unrelated dirty work;
last known vendor-aws dirty ops/dmca-rehearsal.mjs belonged to another Lead.
Use AWS profile aerobeat, CLI ~/.local/bin/aws; never print credentials.

## Earlier decisions (historical)

Decisions:
1. Fixed nightly window 00:00–06:00 ET, mainly for backfill until it is done. While Sparks
   are claimed, they take jobs; AWS joins only when more than 10 are queued.
2. Testing: Derrick has the Sparks claimed for test runs (no AWS cost), then hands them back.
3. Credentials: Derrick creates IAM user `aerobeat-spark-worker` with
   `aerobeat-vendor-aws/ops/spark-worker-policy.json`; key goes in `~/.aws/credentials`
   (profile `aerobeat-spark-worker`) on each Spark that runs workers.
4. Nightly windows are arranged with the Spark Center Coordinator once backfill is cleared.

Original: No Spark windows will
be taken until then: a GPU window stops DeepSeek for the whole fleet. Owner: Pico (Task
Lead under the AeroBeat Coordinator).

## Goal

New charts are made on the home DGX Sparks when they are available, and AWS GPUs start
only when the queue backs up or the Sparks are unavailable. That keeps AWS cost near
zero for normal load and keeps waits short at peaks.

## How it works

**One queue, any worker.** Every worker, AWS or Spark, already claims jobs from the same
DynamoDB queue (`aerobeat-queue`) with leases and heartbeats. A crashed or stopped worker's
job returns to the queue when its lease lapses. No new routing service is needed.

**Spark worker.** The same `aerobeat-vendor-aws/src/worker.js`, run on a Spark from
`~/aerobeat-worker` (set up by `aerobeat-bsgen-service/ops/setup-gpu-worker.sh`), with:
- credentials: a new narrow IAM user or role for Spark workers that can only read and write
  the chart bucket and the `aerobeat-*` tables (no EC2, no IAM). Derrick creates the key,
  as with the agent key, and sends it the same way;
- `NO_SHUTDOWN=1`: on a Spark the worker exits when idle instead of powering off the
  machine;
- up to 4 processes per Spark (measured sweet spot, 2026-11-29).

**When Sparks run.** Only inside windows granted by the Spark Center Coordinator (chip
session-0c20067c). Two options for Derrick:
1. **Fixed windows** (recommended to start): e.g. a nightly window when DeepSeek is
   least used. Requests made during the day wait for AWS or for the night run.
2. **On request**: a small controller asks the Spark Center for a window when the queue
   is non-empty. Faster, but stops DeepSeek unpredictably.

**When AWS starts.** The API's launcher already has a threshold (`WORKER_MIN_QUEUED`).
With Sparks in use:
- during a Spark window: AWS starts only if more than N jobs are queued (N = 10 to start);
- outside a window: AWS starts on the first queued job (today's behaviour), so athletes
  never wait for a window.
The API learns whether a Spark window is active from a small `aerobeat-workers` status
item the Spark worker writes with a heartbeat (expires after 2 minutes).

**Backfill.** Bulk regeneration (new bsgen version, popular-song cache) runs only on
Sparks, at low priority, never on AWS.

## Steps (after approval)

1. Narrow Spark worker credentials (Derrick: create IAM user `aerobeat-spark-worker`
   with the provided policy; send the key).
2. Worker heartbeat item; launcher reads it to pick its threshold. Unit tests.
3. Spark launch script: start N worker processes under setsid, exit on idle, stop
   cleanly on SIGTERM (so the Spark Center can end a window early).
4. Live test in one agreed window: queue jobs, Sparks take them, AWS does not start;
   queue above N, AWS starts as overflow.
5. Docs and cost notes.

## Decisions needed from Derrick

- Fixed nightly window or on-request windows (and the hours, if fixed).
- Whether backfill of the popular-song cache should start in the first window.
