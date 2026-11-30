# AeroBeat: Spark-first generation, AWS as overflow

Status: decisions made 2026-11-30 (via AeroBeat Coordinator). Backfill ON HOLD pending the
map-format audit (webcam + VR support); do not start it until the Coordinator relays the verdict.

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
