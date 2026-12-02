# OpenRouter demo allowance and user errors

> Current verified-profile accounting: up to two calls reserve $0.24 per review within the unchanged $2 lifetime cap. See [the later visual quality correction](18-VISUAL-QUALITY-CORRECTION.md); historical single-call measurements below remain unchanged.

Current implementation, December 2, 2026. This is a local runtime change; no GCP deployment or reviewer-accuracy claim follows from it. The original five-video authorization is $3 total including retries and verification. The local demo uses a stricter **$2 shared lifetime allowance**, covering the owned-clip smoke test and subsequent evaluations together.

## What runs where

The ten application containers run locally. FFmpeg prepares video evidence on the machine; OpenRouter runs model inference remotely. Local Ollama is disabled on this workstation after a vision model attempted to allocate 10.6 GiB alongside Docker on a 16 GB Mac. Docker's 8 GB allocation is a ceiling, not measured container usage. Run builds and corpus decoding sequentially; do not load a local model alongside them. No other project's services need to stop.

The original visual baseline described below now has the optional [audio/dialogue extension](17-AUDIO-STORY-ANTHROPIC.md), including direct Anthropic readiness.

The `openrouter-frames` profile pins `google/gemini-2.5-flash-lite` through Google AI Studio. It sends at most 24 sampled JPEG frames and, when local transcription succeeds, the automatic dialogue. It never sends strategist notes or series references. Sparse visual coverage remains partial; the new slice separately reports actual audio/story coverage. Lip sync remains unsupported; an empty output is not proof of a flawless episode.

## Spending contract

| Setting | Default | Meaning |
|---|---|---|
| `DEMO_BUDGET_USD` | `2` | Shared lifetime allowance across all sessions and providers |
| `REVIEW_BUDGET_USD` | `0.20` | Maximum cumulative reservations for one review |
| `DAILY_BUDGET_USD` | `2` | Additional daily admission ceiling |
| `OPENROUTER_CALL_RESERVATION_USD` | `0.12` | Conservative reservation for the pinned OpenRouter call |
| `DEMO_EXPIRES_AT` | empty | Optional UTC expiry, e.g. `2026-12-10T00:00:00Z` |

A PostgreSQL transaction lock serializes admission. Every existing `workflow.calls.reserved_usd` contributes, including failed, cancelled, uncertain, settled and old calls. The allowance does not reset at midnight, when a browser session changes, or when containers restart. Do not delete the database volume to refresh credits. Fixture calls use no model allowance.

The adapter checks the live public endpoint catalog before each admission. At the December 2 price pin, a full 1,048,576-token input context at $0.10/M plus 2,048 output tokens at $0.40/M, plus an extra listed image charge for each of 24 images, gives a conservative $0.1056792 bound. A $0.12 reservation covers that bound. The request caps output, disables reasoning, requires structured outputs, pins routing, denies data-collection routes and disables fallback. Unknown pricing or capability changes stop inference for operator review. [Endpoint catalog](https://openrouter.ai/api/v1/models/google/gemini-2.5-flash-lite/endpoints), [routing and price caps](https://openrouter.ai/docs/guides/routing/provider-selection), [structured outputs](https://openrouter.ai/docs/guides/features/structured-outputs).

Settled calls retain their entire reservation. Provider-reported `usage.actual_cost_usd` is recorded separately; missing actual cost remains unknown. Timeout or ambiguous dispatch keeps the reservation held, with no automatic paid retry. These controls limit this application's authorized calls under the checked pricing contract; they cannot control unrelated use of a shared provider key or upstream billing defects. The existing shared key's account-wide limit is unchanged.

## User experience and API

Every studio page shows **Shared demo allowance**, remaining, allocated and held amounts. This is Fravli's application allowance, not OpenRouter wallet balance. The UI refreshes after review state changes, on focus, every 15 seconds, and before paid uploads. It disables paid review when allowance is unavailable, expired, exhausted or insufficient for the configured reservation. The free fixture remains usable.

New uploads select the connected OpenRouter profile by default (or another available live profile, then fixture if none is connected). Selection alone makes no model call: the user must press Start review. **Try a sample** always uses the free fixture. Completed fixture reviews offer **Run AI review**, which creates a separate review using the existing upload, refreshes the allowance before admission and uses a stable idempotency key. The original fixture remains explicitly simulated. A late fixture response cannot populate the new AI review.

`GET /api/demo-budget` requires a browser session and proxies the authenticated internal `GET /v1/budget`. Values are decimal strings: `limit_usd`, `allocated_usd`, `held_usd`, `remaining_usd`, `per_review_limit_usd`, plus `status` and optional `expires_at`. Unavailable totals are not presented as measured zeros. API admission is a preliminary check; the transactional model-call reservation remains the authoritative spending gate. Idempotent review replays do not require new allowance.

Errors use stable codes and fixed public messages. Provider 402 means the provider has no usable credit, distinct from exhausted Fravli allowance. Invalid keys, rate limits, unavailable models, timeout, price drift and invalid model output receive distinct instructions. Raw upstream bodies, credentials and exception text never become public diagnostics. A timeout does not invite a blind retry when its charge may be uncertain.

## Configure a local clone

1. Follow the main README startup instructions and retain fixture mode while setting up.
2. Save an operator-owned `OPENROUTER_API_KEY` privately in ignored `.env` (mode 0600). Never paste it into chat, screenshots or a public issue. Only the AI gateway receives the key.
3. Set `OPENROUTER_MODEL=google/gemini-2.5-flash-lite`, the allowance values above, `ENABLE_OPENROUTER=true`, `ENABLE_LIVE_AI=true`, and leave the other live adapters disabled.
4. Recreate only this project's API, orchestrator and gateway: `docker compose -p fravli up -d --no-deps --wait api orchestrator ai-gateway`.
5. Open `/studio/new`, confirm OpenRouter is selected and first upload the owned `apps/studio/public/demo.mp4`. Verify the final result, recorded provider usage, allowance reduction and actionable failures. No retry is automatic.

The application does not currently offer user-entered BYOK, invite-specific quotas or accounts. Those remain planned; operator-managed environment configuration is the implemented connection path. For a public demo, use a dedicated restricted provider key and access controls before broad sharing.

## Validation recorded December 2

- 130 unit/contract checks and 47 subtests passed; the opt-in PostgreSQL test is skipped by the offline suite and passed separately against a disposable database.
- The real PostgreSQL race admitted exactly one of two $.12 requests under $.20 remaining allowance. A fresh process read the same $.08 remaining after settlement and day rollover. The test database was removed.
- Nine real gateway API tests passed, including session-protected allowance access. The production studio build/type check passed.
- Browser tests passed exhausted, expired, unavailable and insufficient allowance; fixture access; pre-upload revalidation; cancellation during that check; structured provider-credit errors; and phone-width layout. Those failure states use intercepted responses, not real provider exhaustion. The separate real fixture browser test passed upload, playback, evidence, seek, theme and responsive flows.
- The subsequent fixture-to-AI UI fix passed the production build/type check, full fixture browser flow, allowance suite, navigation/cancellation regressions and mocked conversion suite. Conversion checks cover explicit-click admission, same-upload reuse, stable retry identity and delayed fixture responses. No paid calls were made for this UI fix.
- Four bounded owned six-second OpenRouter attempts were recorded. The first two hit the provider's JSON-schema state-complexity rejection. The wire schema now retains required fields/types/enums but removes nested length/numeric bounds; the full Pydantic bounds still validate responses locally. The third response failed validation; its exact validation substage was not retained, so its root cause is not asserted. Added safe generation-ID/stage diagnostics and the documented `Google` response display-name alias without changing routing. [OpenRouter response example](https://learn.openrouter.ai/courses/first-request/read-the-response).
- The fourth attempt passed: 12 frames, one schema/evidence-valid but unverified finding, expected partial coverage, 4,344 input tokens and 211 output tokens, 5.966 seconds wall time. The provider reported **$0.0005188** for that successful call. This is connection/contract evidence, not accuracy or the total invoice for all attempts.
- At that checkpoint, the shared ledger contained **$.12 allocated + $.36 held**, leaving **$1.52** of the $2 allowance. Later audio/dialogue smoke calls are recorded in [the newer build slice](17-AUDIO-STORY-ANTHROPIC.md). Failed/uncertain reservations were not refunded. Source media, responses and diagnostic artifacts remain ignored/private; no customer episode was sent during these smoke tests.

The local OpenRouter profile is enabled; Gemini and Ollama remain disabled. Independent source audits found no remaining blocker after reservation-error propagation and cancellation fixes. M1 remains unapproved/untagged, and the five-episode human-adjudicated benchmark and hosted release are still pending.

## Manual acceptance

Open [local studio](http://localhost:18730/studio/new). Confirm the allowance card is readable in light/dark mode and on a phone-width viewport. The fixture should upload, show explicitly simulated findings and seek correctly without reducing the allowance. OpenRouter should clearly identify remote frame analysis. Any failure should tell you what happened and whether the demo owner needs to act. Automated browser tests mock exhausted/expired/unavailable/provider-error responses without consuming money; they are not claims of actual account exhaustion.

For an existing simulated review, refresh its page and click **Run AI review**. Confirm that the new review identifies OpenRouter and the old fixture remains unchanged. This reserves up to $.12 when inference is admitted. Character consistency, continuity and visual defects use sparse sampled frames; audio, lip-sync and story remain unsupported. If a response is lost, check Library before creating any separate review.

M1 is still awaiting Mo's explicit acceptance. The five supplied episodes need a real baseline and human-adjudicated comparison; no accuracy score is established by these checks.

## 🔌 Connections needed

| Connection | Status | Validation it enables |
|---|---|---|
| Operator OpenRouter key | Configured privately on Mo's machine; new clones supply their own | Paid frame-review smoke test |
| BYOK / invite access | Planned, not implemented | Per-user provider and entitlement tests |
| Dedicated GCP deployment | Pending | External browser and recovery verification |
