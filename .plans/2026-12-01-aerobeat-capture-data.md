# AeroBeat Capture Data: recording athlete motion per run

Status: **approved and live (API) 2026-12-01.** Derrick: on for all signed-in athletes, **opt-out** (`PUT /v1/me/prefs {captureOptOut}`); uploads deferrable. Built: presigned PUT size-locked to the declared `bytes` (≤10 MB), idempotent complete, list/read, 90-day lifecycle (in deploy.sh). Not built: best-run pinning (with ghost mode). Original draft below.

Was: Owner: Pico (API/storage). The game side
(recording, replay) belongs to the VR gameplay Lead. Derrick asked for it via the
AeroBeat Coordinator.

## Summary

- When "Capture Data" is on for an account, the game records each run's motion and uploads
  it after the song. That means head and both controllers in VR, or pose landmarks from the
  webcam, along with the map, difficulty and the judge's hit/miss events.
- **Purpose:** replaying runs and reproducing bugs now; "ghost mode" (play against a past
  run) later.
- **Start:** an opt-in flag on the account, for dev and admin accounts only. Derrick's
  account is on.
- **Storage:** compressed files in S3, never public, deleted automatically after 90 days
  unless pinned.
- **Size:** about 0.5–1.5 MB per song after compression.

## What is recorded (per run)

| Part | Rate | Contents |
|---|---|---|
| Header | once | athleteId, map (provider:id), chartKey, difficulty, mode, input (vr/webcam), app version, device, start time |
| VR tracks | 72 Hz | head + 2 controllers: position (3 floats) + rotation (quaternion, 4 floats) |
| Webcam tracks | ~15 Hz (the game's pose rate) | 33 landmarks × (x, y, z, visibility) |
| Judge events | per note | note id, time, verdict, error ms |

Stored as binary frames: float32 arrays with a JSON header, gzipped.

## Size per song (3.5 minutes)

- **VR:** 72 Hz × 3 devices × 7 floats × 4 bytes ≈ 6 KB/s raw, about 1.3 MB raw per song.
  Motion is smooth, so float16 plus delta encoding plus gzip should bring it to about
  0.3–0.5 MB.
- **Webcam:** 15 Hz × 33 × 4 floats × 4 bytes ≈ 7.9 KB/s raw, about 1.7 MB raw per song.
  About 0.5–0.8 MB compressed.
- **Judge events:** under 50 KB.
- **Total:** about 0.5–1.5 MB per song.

## API

- **`POST /v1/captures`** (signed in; capture flag on): returns
  `{uploadUrl, captureId, expiresIn}`. The URL is a presigned S3 PUT, capped at 10 MB, to
  `captures/<athleteId>/<captureId>.bin.gz`. The upload goes straight to S3, so Lambda's
  6 MB limit doesn't apply.
- **`POST /v1/captures/:id/complete`** `{map, difficulty, mode, input, bytes, durationSec}`:
  records the capture in `aerobeat-activity` (kind `capture`), linked to that run's
  `song_play` event.
- **`GET /v1/captures?map=..`** (own captures) and **`GET /v1/captures/:id`**: return a
  presigned GET URL (dev/admin can read any).
- **Flag:** `roles`-style capability `capture` set by the admin route. `/v1/me` returns
  `capture: true`.

## Retention and privacy

- S3 lifecycle deletes captures after 90 days. Ghost mode would keep an athlete's best run
  per song (pinned) until they turn capture off or delete their account.
- Captures are deleted with the account.
- **Privacy policy line** (added when capture goes beyond dev accounts): "If you turn on
  Capture Data, we store your movement data (head and hand positions in VR, or body
  landmarks from your camera, never video) for each song, to replay runs and compare
  against your past runs. It is deleted after 90 days and is never shared."

## Could it be on for everyone later?

- **Storage cost:** 1 MB × plays. At 10,000 plays a day that's about 300 GB a month
  stored. With 90-day retention, about 900 GB steady state, roughly $20/month in S3, plus
  PUT requests (about $1.50/month). Affordable.
- **Bandwidth for players:** 1 MB per song upload is fine on Wi-Fi. On mobile data,
  default to Wi-Fi-only uploads.
- **Recommendation:** viable. Make it opt-out rather than opt-in once ghost mode ships,
  with "keep only best runs" as the default for non-dev athletes to cut storage about 10×.

## Slices

1. Flag + presigned upload + complete + list/read routes, plus the S3 lifecycle (0.5 day). E2E with a dev account uploading a synthetic capture.
2. Game recorder and uploader (VR gameplay Lead).
3. Replay viewer (dev mode) and ghost mode (later).
