# Session Anthropic connection

December 5, 2026. This extension lets a reviewer supply their own Anthropic API key through Settings. The connection is private to their existing browser session. Implementation and release verification are recorded below; no funded Anthropic account or successful live Anthropic review is claimed.

## Reviewer flow

1. Open the hosted studio with the supplied demo login, then Settings → Anthropic connection.
2. Enter an Anthropic API key and acknowledge that explicit live reviews send selected frames/transcript to Anthropic and charge that account. A Claude chat subscription is not an API key.
3. Save the connection. Saving performs no provider request and does not check authentication, model access or account funding. The UI states that the live test is pending. No review starts automatically.
4. Return to New review and select Anthropic frames/dialogue. Start a review only when prepared to authorize charges on that account. The selected profile is frame/transcript-only; it is not the direct-audio episode profile and does not provide its six-category rating contract.
5. Disconnect in Settings when finished. Keys expire after eight hours or on AI-service restart; reconnect if needed. Clearing cookies loses session access but does not immediately erase server memory—the expiry still applies.

No keys should be sent in email/chat, screenshots or Git. Browser key input is masked and not persisted in browser storage. The server necessarily handles the secret; reviewers must trust the deployment operator.

## Local setup

Fresh clones keep browser key entry disabled. To enable it, set `ENABLE_SESSION_ANTHROPIC=true` and `ANTHROPIC_PRICE_REVISION=haiku45-2026-12-05` in private `.env`, then rebuild the current source with `docker compose -p fravli build` and recreate services with `docker compose -p fravli up -d --wait`. This updates the API, orchestrator, AI gateway and studio together. Leave `ENABLE_LIVE_AI=false` to keep operator-funded profiles off. The session flag authorizes only explicit reviews using a saved session key; it does not start calls. When session mode is enabled, the browser Anthropic profile never falls back to the operator’s static key. Preserve the existing review cap/ledger. The price pin expires December 13 at 00:00 UTC and must be reviewed before extending use.

## Isolation and billing

The API uses the existing session, exact Origin and CSRF checks. Secrets cross the authenticated internal API boundary into the AI gateway, where a bounded, in-memory store keeps them. No raw key enters job payloads, database records, media, results, logs or backups. Jobs bind a non-secret immutable connection identifier; replacement, expiry, disconnect or server restart invalidates that binding instead of switching an older job to a different key. The gateway checks the current fenced stage and its authoritative job owner before resolving a connection. There is no fallback to another reviewer's or operator's key.

The hosted operator-funded profiles remain disabled. Session Anthropic is separately enabled; a visitor without their own saved connection continues to see fixture preview. Explicit review submission uses the existing shared review spending limit and durable reservations. The current $4.96 remaining is **unreserved application headroom**, not provider money. The $5.40 cap, $.44 existing hold and historical local reservations stay unchanged. A Claude frame review reserves $.24 for up to two $.12 calls with visual verification enabled. Actual account charges can be lower; reservations are conservative safety accounting, not an invoice.

Saving a key does not determine its provider balance. An empty, invalid or restricted account can still fail when a review begins. Errors must explain that distinction; no automatic retry or fallback is performed. Disconnect prevents later dispatch through that connection; a request already sent may complete and be billed.

## Provider contract

The existing direct adapter uses `claude-haiku-4-5-20251001`, sampled JPEGs and available transcript. It performs a free token-count preflight before admitting generation, then retains existing bounded-generation and evidence checks. Official [Haiku 4.5 documentation](https://platform.claude.com/docs/en/models/haiku-4-5/overview) was checked December 5: standard input/output prices remain $1/$5 per million tokens. The price pin is renewed through the hosted demo expiry, December 13 at 00:00 UTC. Pricing verification is not credential or live inference validation.

## Verification and release

Implementation checks passed: 434 tests plus 126 subtests (two optional database tests skipped), six release-configuration checks, and both frontend TypeScript checks. Independent review cleared session isolation, immutable job binding, explicit credential propagation through both model passes, expiry/revocation/restart behavior, no fallback, bounded input and redacted errors. Mocked browser tests passed consent, CSRF header, immediate key clearing, no browser-storage retention, malformed-response redaction, zero review/asset starts and 320/390/768-pixel layouts. No provider request was made.

Deployed source `d380f423a898e7db777895aef0f500d3c2768a03` to the existing GCP demo. All 13 immutable AMD64 image references and 11 healthy running services were verified, with new credential-module hashes matching in five backend images. The API and AI gateway have session mode enabled, operator inference disabled and the renewed provider pin. A pre-release database/media/config backup and the prior image lock were retained; runtime configuration is backed up privately off the VM. No schema migration was needed.

Actual HTTPS connection checks passed: two independent sessions, CSRF/Origin rejection, malformed-input redaction, save/status/disconnect, no secret or connection ID returned, non-cacheable responses, session-only profile availability and unchanged allowance. Deliberately fake keys exercised storage only and were removed; no provider request was made. A test initially required exactly `no-store`; it was corrected to accept the application’s stricter `private, no-store` header, after which the complete endpoint check passed.

The real hosted browser flow passed consent, saving, cleared fields, no key in browser storage, profile selection, disconnect, zero automatic review starts, no page errors and responsive layout. Desktop and settled mobile screenshots were inspected. Nine hosted API regression checks passed in 46.53 seconds, and the real browser fixture upload/playback/evidence/seek/reload/themes/sidebar/mobile/delete flow passed. The ledger remains $0 allocated + $.44 held, leaving $4.96 of $5.40.

Funded Anthropic authentication, generation and end-to-end inference remain untested. No AI credits were spent on this extension. M2 quality and M3 manual acceptance remain open.

## 🔌 Connections needed

| Item | Remaining check |
|---|---|
| Foxelli’s funded Anthropic API key | Account/model access and a real end-to-end review; not just string validation |
| Human review of findings | Existing M2 accuracy limitations remain; connecting a key does not resolve them |
