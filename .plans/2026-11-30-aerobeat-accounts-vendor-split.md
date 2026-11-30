# AeroBeat accounts and billing: vendor split and web manager

Status: DONE 2026-11-30 (steps 1-4; step 5 READMEs done, architecture docs via the
separate docs pass). Owner: Pico.

Result: athletes table live (Derrick migrated as admin; tiers apply on the next request);
aerobeat-vendor-cognito, aerobeat-vendor-stripe, aerobeat-web-vendor-cognito,
aerobeat-web-api published; check-seams forbids vendor imports in the service; live
recheck passed; real-browser sign-in test passed. Bug found and fixed: the API answered
CORS preflight with 400, which would have blocked every signed-in browser call.
Parent: `2026-11-29-aerobeat-athlete-accounts-and-tiers.md`.

## Why

Sign-in and billing went live with Cognito and Stripe code inside
`aerobeat-bsgen-service`, and the athlete's tier stored as a Cognito attribute. That
breaks the project rule that vendors sit behind AeroBeat interfaces in their own repos,
and makes a vendor the owner of who is paid. This plan fixes both without changing
behaviour, then adds the browser-side manager the game will use.

## Target shape

Server:
- `aerobeat-vendor-cognito`: verify Cognito ID tokens; nothing else knows Cognito.
- `aerobeat-vendor-stripe`: checkout, billing portal, webhook verification and mapping.
- `aerobeat-bsgen-service`: only seams (`IdentityProvider`, `BillingProvider`,
  `AthleteStore`); no vendor names.
- `aerobeat-athletes` (DynamoDB via `aerobeat-vendor-aws`, local store for tests):
  canonical record per athlete: AeroBeat athlete id, tier, linked sign-in identities
  (`cognito:<sub>`), billing customer reference. Tier is read from here, not the token,
  so changes apply immediately.

Browser:
- `aerobeat-web-vendor-cognito`: hosted sign-in redirect, PKCE code exchange, token
  refresh, sign-out.
- `aerobeat-web-api`: the manager singleton. `signIn()`, `signOut()`, `athlete`
  (id, email, tier), `onChange`, `fetch()` with the token attached, `subscribe()`,
  `manageBilling()`, song requests and job status later. No vendor names; the vendor
  is injected. No browser Stripe repo: checkout and portal go through our API.

## Steps

1. Athlete store seam + local + DynamoDB implementations; migrate existing athletes
   (Derrick admin) from Cognito attributes. Tests.
2. Extract `aerobeat-vendor-cognito` and `aerobeat-vendor-stripe`; service depends on
   seams only; check-seams guards vendor imports. Tests green.
3. Lambda composes vendors; deploy; rerun the live checks (free quota, admin tier route,
   signed Stripe event changes tier, forged event refused).
4. `aerobeat-web-vendor-cognito` + `aerobeat-web-api` with unit tests and a Chromium test
   page that signs in, shows the athlete, calls the API, and signs out.
5. Docs (repo READMEs; architecture docs are being refreshed by a separate docs pass).

## Not in scope

Game UI (sign-in button, Subscribe, Manage billing): AeroBeat integration, later.
