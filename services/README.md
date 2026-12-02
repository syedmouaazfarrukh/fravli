# Backend service implementation

> Current M2 implementation: [episode assessments](../documents/20-EPISODE-ASSESSMENT.md), [frozen quality failure](../documents/22-M2-LIVE-RESULTS.md), and [bounded Haiku route/audio citation correction](../documents/23-M2-PROVIDER-COMPARISON.md). Lite episode is enabled in the operator’s local environment; fresh clones remain fixture-only. Haiku is frame-only and requires the documented $0.48 two-pass allowance. Passing integration tests does not establish perception quality.

The backend runs as six separate containers: browser API, orchestrator, media worker, review worker, AI gateway and private media store. PostgreSQL and the frontend/gateway containers are composed at the repository root. `migrate` and `evals` are on-demand Docker targets. FFmpeg is installed only in the media worker image.

All Python direct and transitive dependencies are pinned with hashes in `requirements.lock`. To run the source tests in an isolated Python 3.12 environment:

```bash
uv venv --python 3.12 .venv
uv pip sync --python .venv/bin/python services/requirements.lock
PYTHONPATH=services .venv/bin/python -m pytest tests services/tests
```

The actual-decoder test needs FFmpeg installed. Its generated source has a nonzero presentation timestamp and checks the source/proxy mapping. It uses no customer footage and no model API.

## Runtime boundaries

- `api.py` owns only `product.*`; anonymous sessions use hashed random cookies, expiry, CSRF and explicit Origin validation (same-port localhost/127.0.0.1 aliases for local deployments; exact origin for hosted deployments). Upload parsing and storage are bounded, with one concurrent upload. Review creation and the durable product outbox are one transaction. Versioned result publication rejects stale updates. Users can only retrieve their session's assets, reviews and evidence.
- `orchestrator.py` owns only `workflow.*`; one active review, persisted stages, expiring leases, increasing fences, three crash-recovery attempts, review deadlines, result outbox, cancellation and model-call admission ledger. Job locks precede stage locks consistently. Queue claims serialize with a transaction advisory lock; long-running work never holds a transaction. The API queue admits ten waiting reviews plus one active review.
- `media_store.py` is the sole media-volume owner. HMAC capabilities bind an asset prefix, allowed operations, expiry and byte limit. Atomic immutable writes verify a requested SHA-256, single byte ranges support playback, and durable tombstones reject late writes after deletion. No storage key or token is exposed as a public URL.
- `worker.py media` probes the source, checks duration/resolution, creates H.264/AAC playback, and extracts source-PTS frames at approximately 2 fps. Original audio offset is preserved in the proxy. Generated evidence includes source and normalized review timestamps. Source remains immutable.
- `worker.py review` requests a bounded baseline from `ai_gateway.py`, validates intervals/evidence references/pair requirements and exact duplicates, then submits its fenced result. No worker has database credentials.
- `ai_gateway.py` supports an explicit fixture adapter and opt-in OpenRouter, Gemini and Ollama image adapters. Provider keys exist only in this service. OpenRouter passed an owned-clip connectivity test; reviewer accuracy and the other live adapters remain unvalidated. Cloud inputs are at most 24 sampled JPEGs; Ollama at most eight. No managed provider files are uploaded.

## Public contract

Create a guest session with `GET /api/session` and retain its cookie and returned `csrf_token`. All writes require `Origin: <APP_ORIGIN>` and `X-CSRF-Token`.

| Route | Response / behavior |
|---|---|
| `GET /api/demo-budget` | Session-owned view of shared lifetime allowance, decimal strings, held/allocated totals and expiry; no provider wallet balance |
| `GET /api/profiles` | `{profiles: [...]}` including mode, configured availability and unsupported coverage |
| `POST /api/assets` | Multipart `file`; `{id, filename, status}`; MP4/MOV/WebM magic, then decoder validation |
| `POST /api/reviews` | `{asset_id, profile_id}`, `Idempotency-Key`; 202 `{id}`; reuse with changed input is 409 |
| `GET /api/reviews` | `{reviews: [...]}` for the current session |
| `GET /api/reviews/{id}` | Status, stage, mode, coverage, evidence metadata, issues, usage and `media_ready` |
| `GET /api/reviews/{id}/issues` | `{issues: [...]}` |
| `GET /api/assets/{id}/media` | Authorized normalized proxy; 409 until prepared, 206 for Range, 416 invalid Range |
| `GET /api/evidence/{id}` | Authorized JPEG evidence |
| `POST /api/reviews/{id}/cancel` | Terminal status; durable cancellation dispatch |
| `DELETE /api/assets/{id}` | Tombstones access immediately and retries cancellation/storage deletion |

All HTTP services expose `/health/live` and `/health/ready`; API also exposes `/api/health/live` and `/api/health/ready`. Worker health is `python -m fravli.worker_health`. Internal endpoints require audience-specific bearer credentials, and media access requires per-asset capabilities.

## Limits and explicit M1 gaps

Fixture results are simulated interaction tests. They do not measure visual quality or model accuracy. Real decoder execution does not make fixture findings real.

All M1 reviews finish `partial`: sampled still frames cannot validate lip-sync, audio, story or every temporal defect. Live findings are `baseline_unverified`. This baseline does not yet implement shot detection, cast retrieval, full-resolution crops, dense suspect windows, an independent verification pass, native-video inference or measured provider preflight. These are M2 quality work, not hidden claims about the running baseline.

Provider calls are disabled by default. Enabling a profile requires explicit operator configuration. The call reservation is an operator-configured conservative estimate, not an invoice guarantee; exact model pricing and preflight remain to be measured. Usage preserves provider counters and leaves actual cost unknown. Reservations remain held after uncertain failures, and an ambiguous logical call is not automatically repeated. A settled result can be replayed after a worker interruption. There is no automatic model/schema retry in M1.

Seven-day cleanup deletes source and derived media. PostgreSQL metadata, issue notes and tombstone rows remain; metadata purge and backup retention are not implemented. Deletion retries persist across restarts. Cancellation fences workers and stops new call admission, but cannot undo a provider request already sent. A cancelled FFmpeg process stops at its next polling check. Storage orphan collection and provider-file reconciliation are M2 concerns; the current adapters use inline images and create no provider-managed files. The media store uses one process; its per-asset in-process lock must be replaced before horizontally scaling that service.

The first release is a local demonstration. Per-session limits, one upload slot and queue limits are not a complete internet-facing abuse prevention system. Hosted access controls, deployment checks and backup/restore evidence belong to the GCP milestone.

## 🔌 Connections needed

| Input | Why pending | Verification enabled |
|---|---|---|
| Gemini key/model or private Ollama vision model | Default fixture performs no inference | Live capability/schema/latency smoke test |
| Approved experiment budget and prices | Default live profiles disabled | Measured usage and cost controls |
| Foxelli episodes and strategist notes | Not provided | Real recall, false positives and timing accuracy |

Current OpenRouter reservation, safe-error and allowance contracts: [demo allowance](../documents/16-DEMO-ALLOWANCE.md).


## M2 audio/dialogue extension

`worker.prepare` adds strict `audio_analysis`, `transcript` and an asset-scoped PCM object to the existing prepared manifest. `speech` is an optional isolated HTTP runtime; `speech-prepare` is a one-shot download tool. See [setup, bounds and limits](../documents/17-AUDIO-STORY-ANTHROPIC.md). The orchestrator validates transcript/audio timelines; the API exposes safe text evidence only to the owner. `Issue` now also supports `audio` (signal evidence only) and `story` (transcript plus optional images, with onset inside a referenced dialogue interval). The AI cannot create audio findings; deterministic signal observations are merged by review-worker. Only cloud profiles receive automatic dialogue; Ollama stays image-only.

Direct Anthropic uses the common ledger, a current-lease check before its free evidence-count POST, then a $.12 reservation before Messages. Provider secrets remain confined to ai-gateway. No database migration or reset is needed; old prepared manifests remain valid and retain unsupported audio/story coverage.

## Visual selection and second-pass check

`sampling.py` balances uniform coverage with heuristic cut pairs; `verification.py` bounds image evidence and structured model verdicts. The gateway supports `ENABLE_VISUAL_VERIFICATION=true` for OpenRouter/Anthropic, reserving $0.24 before up to two generations. `POST /v1/calls/record-held` requires a current stage fence and preserves failed-check audit data while leaving the ledger reservation held and non-replayable. Public output excludes audit payloads. [Quality correction contract](../documents/18-VISUAL-QUALITY-CORRECTION.md).


## M2 episode output and source-audio contract

The opt-in episode profile sends at most 48 context/detail/dense images and source-aligned mono16kHz WAV. `prepared.audio_duration_ms` records actual decoded audio, independent of transcription. Source-audio evidence is absent without valid provenance; the gateway verifies header duration and payload completeness. Audio/lip claims must stay inside the heard span. Character/continuity issue time identifies the later revealing frame.

The strict wire schema remains in place. A bounded record parser withholds malformed independent records, preserving valid ones; unsupported ratings become null, never repaired numeric scores. Unusable envelopes/truncated responses fail. `usage.output_validation` carries static withholding diagnostics, not raw content. Private grounded character/prop observations and failed provider responses live only in `workflow.calls.result.audit`; public output excludes them. Valid usage is retained before content validation and held failures remain non-replayable. Metadata has no automatic purge yet, as disclosed above. No budget migration, release, reset or additional call is part of these changes.


December2 postbenchmark corrections: verification now requires consistent reported source-state transitions; category deductions require a retained finding with shared evidence, and conflicting5/5ratings are withheld. These are structural checks, not perception guarantees. Bounded raw responses/provider errors stay in operator audits; cached gateway replay explicitly projects only issues/usage. See [M2 live results and remaining quality blockers](../documents/22-M2-LIVE-RESULTS.md).
