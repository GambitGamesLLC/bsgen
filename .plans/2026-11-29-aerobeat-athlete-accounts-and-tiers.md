# AeroBeat athlete accounts and tiers

Status: approved 2026-11-29. Step 1 done (both policies live). Step 2 in progress.
GPU quota approved 2026-11-30 (8 vCPU).

**Live (2026-11-30):** pool `us-east-1_5vfqfRKzQ`; app client `aerobeat-game`
(`5muqonff85cduklpdd0941qftn`, public, code flow, callbacks aerobeat-workouts.com,
www, localhost:5173 at `/auth/callback`); managed login v2 at the Cognito prefix domain
`aerobeat-workouts.auth.us-east-1.amazoncognito.com`. Certificate for
`auth.aerobeat-workouts.com` is issued, but Cognito refuses that custom domain until the
apex `aerobeat-workouts.com` has an A record (the game site is not deployed yet). Move
to `auth.` once the game site is live; Google's redirect URI changes then.

**2026-11-30 (Stripe LIVE, done):** live product/price/portal/webhook created; Secrets
Manager `aerobeat-stripe` now holds the live config (test config kept as
`aerobeat-stripe-test`). Tester code `AEROBEAT-TESTER` (100% off forever, 10 uses).
Verified with Derrick's real checkout: $0 invoice paid, subscription active and linked,
checkout.session.completed delivered; portal cancel -> cancel_at_period_end and
customer.subscription.updated delivered, no errors. Billing complete; game UI (sign in,
Subscribe, Manage billing) belongs to the AeroBeat integration.

**2026-11-30 (Stripe, test mode):** Gambit Games LLC Stripe account (fallback: AeroBeat is
a product, no DBA). Product AeroBeat Premium $5/month, no trial (Derrick). Checkout,
customer portal, signed webhooks live at api.aerobeat-workouts.com/v1/billing/*; secrets in
Secrets Manager `aerobeat-stripe`. Verified: Derrick paid with a test card in real
Checkout -> athlete became paid; a signed cancellation event -> free. Fixed: events for
deleted accounts were retried forever. Remaining: go live (move product/price/portal/
webhook to the live key Derrick sent; it is stored on pico, unused).

**2026-11-30 (API):** steps 3–4 done. The API verifies Cognito ID tokens, reads
`custom:tier` (default free), and has the admin tier route. Live test with real Cognito
users passed (free 3/day then 429, YouTube refused for free, promote to paid works after
token refresh, no self-promotion). Derrick's Google account is `admin`. Remaining: step 6
(browser auth package) and Stripe (waiting on Derrick's account).

**2026-11-30:** Google sign-in live and verified (Derrick's account signed in).
Site live at https://www.aerobeat-workouts.com (game 0.0.158 + /legal/privacy/,
/legal/terms/, repo aerobeat-website). The `auth.` custom domain is still deferred:
Cognito requires cloudfront:UpdateDistribution, which the agent policy's tag rule
denies for Cognito's own untagged distribution. Sign-in stays on the Cognito prefix
domain until a narrow policy exception is worth adding. Owner: Pico.
Parent plan: `2026-11-28-aerobeat-bsgen-service-architecture.md`.

## Goal

Athletes can register and sign in with email or a social account, and the chart
service knows each athlete's tier (free, paid, admin), so daily allowances, priority
and the YouTube feature apply per athlete.

## Recommended design

**Sign-in: Amazon Cognito**, behind a vendor seam like every other AWS piece.

- Free for the first 10,000 monthly active athletes on direct or social sign-in, then
  about half a cent each on the Lite plan ([Cognito pricing](https://aws.amazon.com/cognito/pricing/)).
- AWS hosts the sign-in pages (email + password, email verification, password reset),
  so no login UI has to be built first.
- Social sign-in: Google first. Apple and Discord later if wanted. Each provider needs
  a one-time app registration by Derrick in that provider's console
  ([Google setup](https://repost.aws/knowledge-center/cognito-google-social-identity-provider)).
- Sign-in pages at `auth.aerobeat-workouts.com` (custom domain), so athletes never see
  an amazoncognito.com address.
- The API checks the Cognito sign-in token on every request (standard JWT check, no
  extra AWS call), and reads the athlete's tier from it.

**Tiers: stored on the account, set by the service, never by the athlete.**

- New accounts are `free`.
- `paid` is set by an admin route today (`POST /v1/admin/athletes/:id/tier`), and by a
  payment provider's webhook later.
- `admin` is set by hand for Derrick.
- Changing a tier takes effect at the athlete's next sign-in refresh (under an hour).

**The game client** (aerobeat-web-*): a small auth vendor package with sign in, sign out,
current athlete and token, using the standard browser redirect flow (no secrets in the
browser). The game's actual UI for this is part of the deferred AeroBeat integration
work with the AeroBeat Coordinator; this plan only provides the package and a test page.

## Decisions (Derrick, 2026-11-29)

1. Google now; Apple and Discord later as needed.
2. **Stripe for paid**, under Gambit Games LLC with an AeroBeat DBA if possible (no new
   LLC). Derrick sets up the Stripe side.
3. Cognito's built-in email for testing; SES from @aerobeat-workouts.com before launch.
4. Second policy now.

## Original questions

1. **Social providers for launch:** Google only (recommended), or also Apple / Discord?
2. **Paid tier source:** admin-set only for now (recommended), or wire a payment
   provider (Stripe, etc.) in this plan?
3. **Email sending:** Cognito's built-in sender (free, about 50 emails a day, "no-reply@
   verificationemail.com") for testing (recommended now), then Amazon SES from
   `@aerobeat-workouts.com` before public launch.
4. **Policy:** the agent policy is 23 characters from AWS's size limit. Cognito work
   needs a second, small policy (`aerobeat-agent-auth`) that Derrick attaches, limiting
   Cognito changes to AeroBeat's own user pool.

## Steps

1. Second agent policy for Cognito (Derrick pastes; Pico verifies with the simulator).
2. Cognito user pool `aerobeat-athletes` (created 2026-11-29: `us-east-1_5vfqfRKzQ`, Essentials,
   deletion-protected) (Essentials or Lite plan), app client for the
   game, `auth.aerobeat-workouts.com` domain and certificate, tier attribute.
3. Service: Cognito token check behind an identity seam (`resolveIdentity`), local fake
   for tests; admin tier route; unit and e2e tests.
4. Deploy: Lambda gets the pool settings; live test with a real test account (free
   allowance enforced, admin can promote to paid, YouTube allowed once paid).
5. Google sign-in (after Derrick registers the Google app).
5b. Stripe: checkout for paid, webhook sets tier `paid`, cancellation sets it back to `free`
    (after Derrick's Stripe account and DBA are in place).
6. Browser auth package + test page; Chromium test of sign in, token, sign out.
7. Docs (API, how to grant tiers, how to add a provider) and plan update.

## Not in scope

The game's sign-in screens and account UI (AeroBeat integration, later), payments,
account deletion flows beyond Cognito's built-in (follow-up Bead), SES production
email (follow-up before public launch).
