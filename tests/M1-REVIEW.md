# Independent M1 review record

Status: independent source review, unit checks, eight real-stack API checks, browser workflow and the containerized evaluation runner passed on the local M1 fixture build. Worker recovery and final seek/readiness/playback screenshots are recorded below; the post-recreation API/browser checks passed. This document does not mark the milestone approved.

## Findings addressed during implementation

| Finding | Resolution inspected |
|---|---|
| API profile discovery depended on provider secrets | Explicit availability metadata; Gemini secret remains confined to AI gateway |
| Global queue count could race across different guest sessions | Global admission advisory lock; each owner's upload count/insert is serialized |
| Existing immutable object checksum loaded the whole file | Streaming file hash |
| Malformed capability data could escape normal authorization errors | Broader malformed-token handling; tamper/scope/expiry tests |
| Cancellation and completion used inconsistent job/stage lock order | Normalized job-before-stage locking |
| Long evidence gathering could dispatch a new provider call after cancellation | Byte/time-bounded streaming gather followed by current-fence reservation immediately before dispatch |
| Review stages received write-capable media grants although only reading | Read-only review capability; write remains scoped to media preparation |
| Physical deletion failures could be acknowledged before cleanup succeeded | Store keeps tombstone and returns 503 so durable cleanup is retried; backend fault-injection test passed |
| Evaluation startup failure could disappear from run denominator | Connection failures recorded per episode; nonzero runner status and immutable run summary |

## Review roles and cross-cutting audit

- **Robustness:** independent reviewer examined upload admission, transaction/outbox behavior, leases/fencing, source-time evidence, immutable object writes, cancellation/deletion and fail-closed provider admission. Findings above were returned to the build owner and fixes were inspected. Actual fault/recovery validation is owned by the backend reviewer and is separate from this source pass.
- **Security:** reviewed browser session ownership, CSRF plus exact Origin checks, authenticated internal routes, capability scope, secret placement, schema roles and private networking. Actual API tests reject cross-session reads/writes and unauthorized evidence. Only the gateway publishes a loopback host port; only media-store mounts authoritative media. This is a scoped M1 review, not a penetration test or production approval.
- **Source/contract consistency:** API, studio and evaluator use the same review flow and fixture designation. Playback returns a normalized proxy; tests compare Range slices with that proxy, not with original compressed bytes. The runner never mounts gold labels into inference services and only scores explicit human decisions offline.
- **Observability:** stage logs identify stage/fence/type without dumping provider payloads, uploaded paths or secrets. Browser errors are surfaced and polling is bounded to a current review, stopping at terminal status with retry delay for connection failures. Compose applies bounded log rotation (10 MB × 3 files per service). No centralized tracing or provider invoice reconciliation is claimed.
- **Performance/resource bounds:** inspected upload/duration/decoded-resolution limits, one-active-review admission, global queue bound, bounded worker scratch and container memory/CPU limits, streamed store responses, bounded image batching and decoder subprocess timeout/termination. Only an owned six-second clip was exercised in this pass; throughput, peak memory and VM sizing for real episodes remain unmeasured. Idle measurements are not peak capacity evidence.
- **Style/accessibility:** marketing/interface review is assigned to the marketing reviewer. This independent browser pass additionally checks narrow layouts, theme persistence, keyboard-accessible controls and a modal flow; it does not substitute for their contrast/focus review or a screen-reader manual check.

## Automated evidence

The repository test suite contains unit checks for maximum one-to-one matching, explicit human eligibility, timing boundaries, duplicate accounting, undefined denominators, run input/annotation separation, failure recording, media ranges, capability scope/expiry, issue evidence validation and the authenticated provider boundary. Fixture-boundary tests assert no provider/RPC/media operation is called. These tests use mocks only where explicitly testing an external boundary; they are not live-model verification.

The API integration suite contacts the actual gateway and exercises real uploaded media, queued processing, extracted evidence, private sessions, CSRF, idempotency, Range playback, invalid media/profile handling, cancellation and deletion. It skips without an explicitly supplied owned fixture path; skipped results are never evidence of runtime success.

## Runtime evidence

- **API integration:** 8/8 checks passed against `http://localhost:18730` in 9.87 seconds initially and 11.88 seconds after final image recreation using the repository's owned six-second geometric MP4. Actual worker extraction produced image evidence and a playable proxy. Tested private-session boundaries, CSRF/Origin rejection, stable idempotency/conflict, byte/open/suffix Range and 416 behavior, unavailable profiles, cancellation and deletion.
- **Browser:** Playwright Chromium passed real file selection/upload → partial fixture review → decoded evidence → timecode seek without forced autoplay → reload the same review → saved dark/light theme → collapse/expand sidebar → 320/390/768px layouts → delete confirmation. No page errors. The portable script is `tests/browser_smoke.py`. Screenshot inspection identified that capture needed to wait for seek completion and the mobile sidebar transition. Those waits are now explicit. Final post-recreation browser checks also demonstrated time advancement under explicit play/pause, and the settled desktop/mobile screenshots were visually inspected.
- **Evaluation container:** the `evals` Compose target submitted the same owned fixture through `http://gateway:8080` with the configured browser Origin, returned `partial`, recorded `provider_calls: 0`, and requested asset deletion. It used a private temporary manifest/output mount and host UID/GID; a separate default-UID write smoke passed on Docker Desktop. The portable Linux-safe command is in the evaluator README.
- **Unit checks:** this reviewer ran 29 scorer/runner/security/evidence/AI-boundary checks successfully in the locked Python 3.12 environment. Backend-owned decoder and capability tests are reported separately by that role. API tests were run with the actual fixture environment, not left skipped.
- **Recovery (backend reviewer evidence):** killed and restarted the actual Fravli media worker during an owned 45-second source, allowed the natural 90-second lease to expire, observed fence 1 → 2 / attempt 2, rejected the old heartbeat with 409, and published exactly one completed review stage and one simulated finding with zero provider calls. Separate running-container checks denied cross-schema access and rejected reads/late writes against tombstoned assets with 410. A physical-delete failure fault test verified retryable 503 while the tombstone stayed in force.

Additional service-restart test passed: while the orchestrator was stopped, queued and cancelled fixture reviews survived an API restart. Restarting the orchestrator delivered both durable outbox entries; the active review produced exactly one completed review stage and one simulated issue, while the cancelled review retained zero issues. No provider calls occurred. Services were restored healthy and synthetic media deleted.

## Remaining acceptance evidence

- The tested recovery case is a media-worker process crash and stale lease. It does not establish host power-loss recovery, backup restore, provider billing reconciliation or high availability.
- Cancellation latency depends on cooperative decoder/worker checks; an already dispatched model request may finish. No guaranteed remote request cancellation is claimed.
- Headless Chromium retained a native loading indicator after some paused seeks despite readyState 4, seeking false, no media error and an updated frame. Explicit playback cleared it. Actual playback and Range tests passed; check the native indicator in the manual browser review. Screenshots show real play/pause state, with no controls hidden or images edited.
- Live adapters are unvalidated against an actual provider account. Admission reservations are accounting limits, not an independently proven upper bound on the provider invoice.
- FFmpeg decoding is bounded and uses explicit input protocol/container restrictions; robustness against malicious compressed media still depends on decoder/container limits and updates. Cloud deployment remains a later milestone.
- Sampled-frame baseline does not provide validated lip-sync, audio, motion or story checks. No strategist examples were supplied, so no real accuracy figure exists.

## 🔌 Connections needed

| Input | Why pending | Validation enabled |
|---|---|---|
| Manual browser/approval gate | Automated local checks passed; Mo has not approved M1 | Human visual, keyboard and native-player acceptance |
| Foxelli examples and human adjudication | No reference data supplied | Recall, false positives and timecode quality |
| Explicit provider connection/budget | Fixture never invokes inference | Live adapter/model/cost validation |
