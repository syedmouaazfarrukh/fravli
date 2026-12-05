# Architecture

> M1 implementation note (2026-11-29): see [current runtime and handoff](milestones/M1.md) and [service contracts](../services/README.md). This document also describes target M2/M3 behavior; implemented sampled-frame baseline, fixture tests and planned quality/release work must remain distinct. Source is currently in `apps/*` and `services/fravli`, with separate container entry points.

Status: architecture contract, updated 2026-11-29. [README](../README.md) describes the runnable M1 baseline; [DECISIONS](DECISIONS.md) records authority. This document includes later quality and deployment behavior beyond M1.

![Illustrated Fravli service inventory](assets/fravli-architecture.png)

Illustrated overview: all ten persistent containers are shown. Only gateway publishes normal host ports. Protocol details below are authoritative; the image omits internal calls for readability.

December 2 implementation addition: the orchestrator now enforces a shared lifetime model-call allowance with a single transaction lock and Decimal accounting. API/studio expose remaining, held, allocated and expired states. The AI gateway adds fixed-route OpenRouter inference; its key is injected only into that container. [Current contract](16-DEMO-ALLOWANCE.md).

## Boundaries and containers

Mo selected a container-based microservices direction, with a separate public marketing site. The ten-service topology below is implemented for the local M1 foundation. It replaces the earlier single-worker design. Each service has a build/release boundary, health contract and resource limit; current runtime checks are recorded in the M1 handoff.

| Compose service | Responsibility | State / dependencies |
|---|---|---|
| `gateway` — Caddy | Single browser entry; `/` marketing, `/studio/*` studio, `/api/*` API; HTTPS on GCP | Certificate/config volume; no database or provider keys |
| `marketing` — Next.js | Public home, product explanation and studio CTA | Static/public content; no private media access |
| `studio` — Next.js | Upload, library/review views, player, timeline and findings inspector | Browser session; calls public API |
| `api` — FastAPI | Browser authentication/authorization, uploads, asset catalogue, review requests and published results | Owns PostgreSQL `product` schema; accesses orchestrator and media store |
| `orchestrator` — FastAPI + scheduler | Durable review/stage queues, leases, deadlines, cancellation, checkpoints and spend reservations | Owns PostgreSQL `workflow` schema; no model SDK calls |
| `media-worker` — Python/FFmpeg | Probe/decode, playback proxies, shot boundaries, timestamped frames, crops and synchronized clips | Claims media stages; reads/writes private media store; bounded scratch volume |
| `review-worker` — Python | Cast/scene context, comparisons, candidate generation, verification and deduplication | Claims review stages; reads evidence; requests additional media stages; calls AI gateway |
| `ai-gateway` — FastAPI | Capability-aware model adapters, structured response validation, usage normalization and provider file cleanup | Provider secrets; asks orchestrator to reserve/settle calls; cloud or private local model endpoints |
| `media-store` — private HTTP service | Immutable object writes, hash checks, Range reads, deletion and storage quotas | **Only service mounting the authoritative media volume**; opaque keys, not public file paths |
| `db` — PostgreSQL | Durable product metadata and workflow state | Dedicated persistent database volume; service-specific roles |

Two additional containers run only when invoked: `migrate` applies ordered database migrations and `evals` runs private dataset experiments/scoring. An optional `ollama` container or operator-managed local endpoint supplies inference; it is not required when using a configured cloud provider. The evaluation runner receives gold labels only for scoring; production review services never receive them.

A persistent volume is storage, not an extra running container. The proposed media store is a thin filesystem-backed service, **not an S3-compatible server**. This adds implementation work: streaming, Range semantics, internal authorization, atomic writes and deletion must be tested. It is chosen to give media a clean service boundary without introducing another storage platform for one VM. Its backend can later move to GCS without changing the worker object contract. Shared filesystem mounts across all workers would undermine that boundary.

### Database ownership and communication

One PostgreSQL container hosts `product` and `workflow` schemas with separate runtime roles. API owns sessions/accounts, assets, review request records and published findings. Orchestrator owns jobs/stages, leases, checkpoint references, model-call attempts and budget ledger. Services never write another service's schema; workers and AI/media services get **no database credentials**. Migration credentials are separate from runtime roles. Sharing one database server is a deliberate demo operating tradeoff, not a claim of independently isolated databases or high availability. Later splitting schemas into databases should not change public contracts.

Use versioned internal HTTP contracts and typed OpenAPI/JSON schemas in a shared contracts package; do not share ORM models across service ownership boundaries. DNS uses Compose service names, not fixed container IPs. Separate edge, internal application, data and inference-egress networks; no internal service publishes a host port by default. Private networking supplements authenticated, audience-scoped internal requests; it is not authorization by itself. [Compose networking](https://docs.docker.com/compose/how-tos/networking/)

The media worker needs decoder dependencies; the review worker needs review code; only the AI gateway needs provider SDKs and provider credentials. Workers may use a common Python base image while remaining separate runtime/release targets. Do not put FFmpeg and all SDKs in every image. One review stage is a bounded workflow task, not an autonomous agent with shell tools.

## Request and processing lifecycle

![Illustrated logical review workflow](assets/fravli-review-flow.png)

The illustration's main arrows show workflow order, not direct worker-to-worker calls. The sequence below is the precise request contract; API/store playback and AI/store access are omitted from the illustration for readability.

```mermaid
sequenceDiagram
    participant B as Studio browser
    participant A as Product API
    participant S as Media store
    participant O as Orchestrator
    participant M as Media worker
    participant R as Review worker
    participant G as AI gateway
    B->>A: Stream upload with session
    A->>S: Write temporary object, finalize hash
    A-->>B: Asset ID, validation pending
    B->>A: Review request plus idempotency key
    A->>A: Product transaction: request + outbox
    A->>O: Retry-safe review command
    O-->>A: Stable review ID
    A-->>B: 202 with durable request ID
    M->>O: Claim media stage and heartbeat lease
    M->>S: Probe source and store aligned evidence
    M->>O: Complete with immutable manifest
    R->>O: Claim review stage
    R->>S: Read selected evidence
    R->>G: Analyze evidence with call identity
    G->>O: Reserve bounded call cost
    G->>G: Invoke configured cloud/local model
    G->>O: Settle usage or uncertain charge
    G-->>R: Typed observations and usage
    R->>O: Verified result manifest
    O->>A: Idempotent result publication
    B->>A: Poll status and findings
    A-->>B: Coverage, findings and authorized media
    B->>B: Seek selected evidence moment
```

The sequence omits PostgreSQL writes for readability; API and orchestrator persist only their own schemas. Upload checks byte/type limits immediately; the media worker performs decoder-based validation before analysis. Rejected media never reaches a provider. Native model calls and their latency do not run inside an upload request.

A product transaction records the review request and outbox command together. The API's bounded outbox dispatcher retries delivery to the orchestrator using a stable request ID. The orchestrator inserts each command once; 202 remains valid if scheduling is temporarily delayed. Status can expose `queued` with a scheduling-delay detail. Final results use the reverse pattern: orchestrator persists a result-publication outbox item, API idempotently validates and stores the immutable result revision, then acknowledges it. Never rely on a successful HTTP request being the only record of work.

Proposed states: `queued -> preparing -> analyzing -> verifying -> completed`. Terminal alternatives: `partial`, `failed`, `cancelled`. Each stage reports counts and elapsed time; avoid invented percentage progress. A review with disabled/failed core modalities is `partial`, even if all enabled work finished. `completed` records configured coverage and does not imply exhaustive detection.

### Durable jobs and recovery

Only the orchestrator claims PostgreSQL stage rows using short transactions with `FOR UPDATE SKIP LOCKED`, `lease_owner`, `lease_expires_at` and a monotonically increasing fencing/attempt number. Workers claim via internal API, heartbeat and submit completion with that fence. Reject expired/stale completions and reclaim expired leases. Never hold a database transaction during media decoding or inference. [PostgreSQL locking clause](https://www.postgresql.org/docs/current/sql-select.html)

Every internal work request carries `schema_version`, `review_id`, `stage_id`, `attempt`, `fence`, `trace_id`, immutable input manifest hashes and deadline. The AI gateway resolves only trusted media-store evidence references, using scoped read access; it does not fetch arbitrary browser-provided URLs. Model calls also carry a unique logical `call_id`; each actual retry gets a separate provider attempt and budget reservation. The gateway must not automatically repeat an ambiguous timed-out provider call. Reconcile or explicitly admit a new attempt, retaining the uncertain charge. An idempotent job is not a guarantee of exactly-once provider billing.

Cache stages by source hash + extraction version + profile snapshot + model revision + prompt/schema version + input manifests. Scope caches to the owner/deployment. Store artifacts durably before checkpoint completion; crashes may leave orphan objects, which a delayed collector removes after checking live references/leases. Additional crops or dense clips requested by review code become media stages through the orchestrator; the review worker does not decode them itself.

Proposed initial policy: one active review, up to ten queued reviews, two retries for transient failures with jitter/provider hints, bounded call concurrency and a configurable review deadline. Worker slots and memory limits separately bound media/review stages. Cancellation fences outstanding work, stops new reservations and attempts to stop active work where supported; incurred costs remain recorded. An unavailable orchestrator makes workers/gateway fail closed for new work. Existing media playback can remain available through the API/store when review processing is degraded.

### Private media contract

Provider-side media needs a durable cleanup contract too. Orchestrator owns a provider-resource ledger in `workflow`: provider/endpoint, resource ID, asset/owner association, upload attempt, creation/expiry, deletion state and last error. AI gateway registers upload intent before transfer, then the returned provider resource ID before allowing dependent calls; it receives no database credentials. On restart, it claims cleanup tasks through orchestrator, deletes provider files idempotently and acknowledges success or records bounded retries. Asset deletion/expiry creates durable cleanup tasks; internal provider IDs never reach browser responses or public logs.

A crash between provider upload and recording its ID can still orphan a file. Use provider idempotency/list reconciliation where available and record an unresolved upload otherwise; rely on documented provider expiry only where verified. Do not claim immediate or complete provider deletion when that endpoint cannot prove it. Cleanup ledger reconciliation and orphan handling are M2 acceptance checks, independent of result generation.

The API streams browser uploads through the media service with bounded buffers and backpressure. Workers and the AI gateway use short-lived service credentials or signed capabilities restricted to an asset prefix, operation, byte limit and expiry; the store never accepts a user-supplied path or external URL. Finalization verifies size/hash and atomically promotes a temporary object to an immutable key. Partial uploads have bounded lifetimes.

Playback stays behind `/api/assets/{id}/media`: API checks the user/session and proxies Range requests to the store, including correct 206/416 behavior and content type. Internal capabilities and storage keys do not become public anonymous URLs. If a future direct object route is added, it needs explicit short-lived access controls and tests.

Deletion first tombstones the asset and fences jobs, then revokes upload grants and persists a storage tombstone before removing source/derived objects. Tombstones reject late writes so an expired worker cannot resurrect deleted media. Reconciliation retries failed deletions, including provider-managed files. Backups follow their separate disclosed retention schedule.

## Evidence pipeline

### Decode and align

Probe streams with ffprobe. Record source hash, stream time bases, first presentation timestamps, rotation, duration, frame dimensions and audio start offset. Use decoded presentation timestamps rather than `frame_number / nominal_fps`, especially for variable-frame-rate media. Store a normalized review timeline starting at the first displayed video frame plus the mapping back to source time.

A browser proxy must preserve playback speed and contain a tested source-to-proxy timeline map. Clip-local model timecodes are translated through clip offset, then snapped to observed evidence. Keyframe seeking is not assumed frame exact; decode through the target boundary. Retain rotation/crop transforms for evidence coordinates.

### Coverage plus targeted detail

Start with shot-boundary detection and a 2-fps coverage hypothesis, plus per-shot start/middle/end samples and frames around cuts. Use adaptive scene detection where motion creates false cuts. The sample rate is tunable; very short defects can fall between frames. [PySceneDetect](https://www.scenedetect.com/api/)

Keep full frames as context and original-resolution crops as detail. Initially request candidate bounding boxes from a vision pass, validate/clip them, and generate deterministic crops. Later compare local face/person/hand detectors only if their recall and runtime justify added models/licensing. Bad crop localization must fall back to full-frame review, not silently discard the region.

Build a tentative cast/scene table from visual descriptions and references. Compare adjacent shots and the top few likely recurring appearances. Do not require identical face embeddings to compare a potential face-change defect; that can split the very identity error we need to detect. Avoid all-pairs comparisons as the default cost grows quadratically. Uncertain identity associations remain candidates, not facts.

### Review and verification

Generate candidates using category-focused prompts with bounded output schemas. Each statement needs source evidence IDs; comparison claims need both moments. Verify using fresh original evidence and surrounding context, rather than only repeating the candidate description. Rejected candidates retain a reason in private debug artifacts for recall analysis.

Densely inspect short suspect windows at a rate suitable for their duration, up to native-rate decoding when necessary. A local motion/photometric anomaly can nominate a window but cannot by itself prove a visual defect. Recheck text at original resolution; unreadability due to an intentionally defocused background is not automatically actionable.

Lip-sync requires visible speaking-face motion, original audio and a verified temporal method. Prototype audiovisual model review and/or a suitable sync estimator against annotated clips. Do not label off-screen narration, silence, occlusion or a transcript alignment error as failed lip-sync. If no validated method is available, report coverage as unsupported and carry this as a core-category gap.

For audio, combine technical signals such as abrupt level changes with audible context. For story, use the episode context, dialogue and shot pacing; severity and actionability require calibration to editorial preferences. Avoid confident claims about an intended plot that is not in the uploaded video.

### Output example — illustrative, not a real finding

```json
{
  "id": "issue_example",
  "start_ms": 12400,
  "end_ms": 13100,
  "category": "character_consistency",
  "description": "The character's jacket changes from black to red across the cut.",
  "severity": "minor",
  "evidence_ids": ["frame_before", "frame_after"],
  "reference_ms": 11900,
  "verification": "supported"
}
```

The API derives display timecode from integer milliseconds. Reject references to missing evidence, timestamps beyond duration, invalid intervals, unknown categories or unsupported severity values. Display confidence only if calibrated; a model's self-reported number is not a probability of truth. Keep observation separate from proposed editorial preference.

## Data model

| Entity | Essential fields |
|---|---|
| Session / account | Owner ID, random session ID, hashed session secret, expiry; later account identity |
| Asset | UUID, owner session, SHA-256, storage key, media metadata, deletion state |
| Review request / workflow | Stable command ID, asset/profile hashes, product request state; workflow status/stage, lease/fence/attempt, timestamps, error code, budget reservations |
| Shot | Asset ID, source interval, extraction version |
| Evidence | UUID, asset/shot ID, PTS, clip interval or crop transform, storage key, content hash |
| Candidate/finding | Job ID, category, interval, description, severity, referenced evidence, verification/dedup state |
| Model call | Job/stage/attempt, provider/model/revision, input hash, usage, measured duration, estimated cost, error status |
| Evaluation run | Dataset/split hash, code/profile/prompt versions, predictions, match decisions and metric counts |

Raw provider responses and transcripts stay private with bounded retention. No training annotations enter inference tables/prompts or production containers. Hashes and caches are scoped to the owning session/deployment; do not reveal another user's existing upload through global deduplication.

## API contract — proposed

| Endpoint | Purpose |
|---|---|
| `POST /api/assets` | Stream upload; validate media; return asset ID |
| `POST /api/reviews` | Queue asset/profile combination; require idempotency key; return 202 |
| `GET /api/reviews/{id}` | Status, stage, coverage, errors and usage summary |
| `GET /api/reviews/{id}/issues` | Validated findings, ordered by time |
| `POST /api/reviews/{id}/cancel` | Cancel pending work |
| `GET /api/assets/{id}/media` | Authorized Range-capable playback |
| `GET /api/evidence/{id}` | Authorized evidence preview |
| `DELETE /api/assets/{id}` | Cancel work and schedule source/derived data deletion |
| `GET /api/profiles` | Safe configured profile metadata, capabilities and availability |
| `GET /api/health/live`, `GET /api/health/ready` | Process liveness and service readiness |

Readiness reports API database/media reachability separately from analysis readiness (orchestrator and both worker heartbeats); it must not call paid model inference per health probe. A separate preflight tests provider configuration with deliberate bounded requests. Start with polling at a modest interval/backoff. Add SSE only when it improves the experience enough to justify reconnect handling.

## Access and data handling

The Foxelli submission flow uses an anonymous server session with a random secret in an HttpOnly SameSite cookie. Authorize every asset, job, result and evidence request against its owner session; unpredictable IDs alone are not authorization. Use CSRF/origin protection for mutations and HTTPS Secure cookies in production. A shared demo invitation gate can limit anonymous access if agreed; this is separate from account management. The broader creator product adds login/signup, owned libraries and settings in a later approved milestone. Keep ownership behind an `owner_id` abstraction so a guest session can be deliberately migrated into an account without exposing other sessions. Authentication remains an API responsibility initially; a separate identity service is not required merely to add another container.

No credentials or arbitrary provider URLs accepted from untrusted browser input. Operators configure endpoints; restrict model endpoint routing to explicit providers or operator-approved local servers. Strip secrets and signed URLs from logs. Treat video text/transcripts as untrusted content that cannot instruct the pipeline to execute tools.

Bound bytes, decoded duration, dimensions, frame count, scratch disk and processing time. Current duration/upload defaults: 300 MB and 240 seconds, extended after inspecting the supplied cuts. The decoder also enforces its existing pixel-area bound. The extractor and orchestrator use duration-derived frame bounds; the studio reads the configured duration from the API. Stream uploads instead of buffering them in API RAM. Parse media in a non-root process with resource/time limits and no shell interpolation of filenames. Permit only supported local-file inputs, not user-supplied network playlists.

Delete temporary uploads on validation failure. Proposed original/derived retention is seven days, subject to decision D05. Deletion cancels new work, fences stale writes, removes local/GCS objects and requests provider-file deletion where supported; backup/provider retention limits must be disclosed. Never expose a public media bucket.

## Source layout

The following directories are planned; only docs and the research skill exist now.

```text
apps/marketing/               Public Next.js website
apps/studio/                  Next.js application with /studio base path
services/api/                 Product HTTP API and product outbox dispatcher
services/orchestrator/        Durable jobs, stage scheduler, budget ledger
services/media-worker/        FFmpeg, extraction and timestamp transforms
services/review-worker/       Evidence review, verification and deduplication
services/ai-gateway/          Capability-aware model provider adapters
services/media-store/         Private HTTP object service + storage backends
packages/contracts/           Versioned schemas and generated clients
packages/python-common/       Small shared utilities; no shared service ORM
config/                       Profiles, prompt versions, gateway configuration
infra/gcp/                    Release/deployment specifications
scripts/                      Setup, smoke, backup and deployment tools
tools/evals/                  Evaluation CLI; private datasets excluded
migrations/                   Explicit ordered product/workflow migrations
tests/                        Contract, integration and browser tests
data/                         Ignored videos, labels and local artifacts
documents/                    Blueprint and progress
.agents/skills/               Reusable research/design skill
compose.yaml                  Local service graph (planned)
compose.gcp.yaml              Standalone production Compose (planned)
.env.example                  Safe configuration example (planned)
```

Production Compose is standalone to avoid accidentally retaining local exposed ports or bind mounts through override merging. Build images once, run migrations as an explicit one-shot service, and verify both ARM64 local and AMD64 deployment paths before claiming portability.

## 🔌 Connections needed

| Item | Why pending | Input | Verification |
|---|---|---|---|
| Real media | No examples available | Annotated Foxelli clips | Sampling, identity and lip-sync coverage |
| Runtime profiles | No models connected | Endpoint/model access | Adapter modality and schema tests |
| Retention/access | Proposed only | Operator decisions | Isolation, expiry and deletion checks |


## December 2: optional speech boundary and dialogue evidence

The M2 slice adds an optional eleventh runtime, `speech`, plus a one-shot `speech-prepare` tool. Media-worker extracts source-aligned PCM, performs bounded signal checks and calls the internal speech endpoint with an asset-scoped capability. Speech has a read-only model volume, no database/provider credentials or runtime internet, one CPU and 768 MiB. Its bounded inference child exits after each job. Failure preserves the visual path. Transcript and signal evidence are stored in the prepared manifest, validated at the orchestrator and returned only through owner-protected review access. Cloud adapters see sampled frames and automatic dialogue; strategist annotations remain excluded. Anthropic counts evidence before reservation but only after a lease check; paid generation follows the shared reservation. See [exact contracts and limitations](17-AUDIO-STORY-ANTHROPIC.md). The existing illustrated diagram/PDF depicts the ten-service foundation and has not yet been redrawn for this optional extension.

## Visual quality correction — December 2

Media preparation now adds bounded low-resolution scene cues while preserving the original 500 ms evidence timeline. The AI gateway balances uniform frames and cut pairs (OpenRouter up to48, Anthropic24) and optionally performs a separate same-model visual check on at most four candidates/24 images. Both generations are admitted together for $0.24 under the unchanged $2 shared ceiling. Internal held-result recording preserves diagnostics without settling or authorizing replay. No new container or database migration is needed. See [the precise contract and limitations](18-VISUAL-QUALITY-CORRECTION.md).


## December 2: bounded OpenRouter model selection

The AI gateway now selects an allowlisted model policy at process startup: Lite retains its frame/direct-audio episode paths; Haiku 4.5 pins the Anthropic endpoint through OpenRouter and accepts frames/transcript only. Price, context, modality and response-route checks fail closed, and no fallback changes the route. Haiku reserves $.24 per call/$.48 per two-pass review. The same 48-frame OpenRouter sampler is used for both models. No new container or database migration was introduced. Runtime remains Lite after the controlled comparison. [Current contract, evidence and remaining editorial/temporal gap](23-M2-PROVIDER-COMPARISON.md).


## December 5 session-key extension

The [session Anthropic connection](27-SESSION-ANTHROPIC.md) adds browser key entry → session/CSRF-protected API → authenticated AI-gateway memory. Only a non-secret immutable connection ID enters the existing job command. The gateway resolves keys from authoritative fenced job ownership, never from browser/worker-supplied owner IDs. No database or new container is required. Existing operator keys remain separate; session review never falls back to one. Restart discards keys and requires reconnecting. This is a bounded single-gateway demo design, not a distributed credential vault.
