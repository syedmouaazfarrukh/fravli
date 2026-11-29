# Architecture

Status: proposed, 2026-11-29. [README](../README.md) describes the product; [DECISIONS](DECISIONS.md) records authority. This document specifies behavior to implement, not running services.

## Boundaries and components

| Component | Responsibility | Durable state |
|---|---|---|
| Gateway (Caddy) | Same-origin routing, upload limits and HTTPS in production | Certificate/config volumes |
| Web (Next.js/TypeScript) | Upload, review progress, profile choice, video and issue inspection | Browser session cookie only |
| API (FastAPI/Pydantic) | Validate requests, authorize job/media access, persist jobs and serve results | PostgreSQL |
| Worker (Python) | Decode, construct evidence, call adapters, verify and publish findings | Stage checkpoints in PostgreSQL and artifact storage |
| Database (PostgreSQL) | Sessions, assets, jobs, evidence indices, findings and usage ledger | Dedicated persistent volume |
| Media store | Original upload, playback proxy, frames, crops and audio | Local volume initially; GCS adapter later |
| Inference adapters | Provider-specific encoding, capability checks, schemas and usage | Usage metadata; secrets excluded |
| Evaluation CLI | Run frozen datasets and compare outputs with gold annotations | Private versioned manifests and reports |

API and worker use the same Python domain package and schema versions. Keep orchestration as an explicit staged workflow. Pydantic validates model responses; use PydanticAI only where a specific adapter benefits from it, not as a dependency for job durability. A role-focused prompt is a review pass, not an autonomous agent with shell/network tools.

## Request and processing lifecycle

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API
    participant S as Media store
    participant D as PostgreSQL
    participant W as Worker
    participant M as Model adapter
    B->>A: Upload media with session
    A->>S: Stream to temporary private object
    A->>D: Save validated asset metadata
    A-->>B: Asset ID
    B->>A: Create review with profile and idempotency key
    A->>D: Insert queued job and config snapshot
    A-->>B: 202 with job ID
    W->>D: Claim job lease
    W->>S: Read source and save evidence
    W->>M: Bounded review calls
    M-->>W: Structured candidates and usage
    W->>D: Checkpoint, verify, publish findings
    B->>A: Poll job/results
    A-->>B: Status, coverage, findings and media URL
    B->>B: Seek on selected issue
```

Proposed states: `queued -> preparing -> analyzing -> verifying -> completed`. Terminal alternatives: `partial`, `failed`, `cancelled`. Each stage reports counts and elapsed time; avoid invented percentage progress. A review with disabled/failed core modalities is `partial`, even if all enabled work finished. `completed` records configured coverage and still does not imply exhaustive detection.

### Durable jobs and recovery

Use a transactional claim with `FOR UPDATE SKIP LOCKED`, `lease_owner`, `lease_expires_at` and a fencing/attempt number. Commit the claim before slow work; never hold a database transaction during inference. Heartbeat active jobs, reclaim expired leases and reject writes from stale attempts. Limit claims to available worker slots.

Cache stages by source hash + extraction version + profile snapshot + model revision + prompt/schema version + stage inputs. Atomically persist stage completion after artifacts are durable. Retries reuse completed checkpoints; a replayed provider call may still incur a second charge. Track uncertain charges after timeouts rather than claiming exactly-once billing. Cancellation prevents new work and tries to stop in-flight work where supported; already incurred usage remains recorded.

Proposed initial policy: one active job, up to ten queued jobs, two retries for transient provider failures with jitter and provider retry hints, and a configurable job deadline. These are product limits to validate, not provider quotas. Return actionable errors for saturation, invalid configuration and unsupported modalities.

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
| Session | Random ID, hashed session secret, expiry |
| Asset | UUID, owner session, SHA-256, storage key, media metadata, deletion state |
| Review job | Asset ID, profile/config snapshot hash, status/stage, lease/attempt, created/started/ended timestamps, error code, budget reservations |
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

Readiness checks database, media store and worker heartbeat; it must not call paid model inference per health probe. A separate preflight tests provider configuration with deliberate bounded requests. Start with polling at a modest interval/backoff. Add SSE only when it improves the experience enough to justify reconnect handling.

## Access and data handling without accounts

Use an anonymous server session with a random secret in an HttpOnly SameSite cookie. Authorize every asset, job, result and evidence request against its owner session; unpredictable IDs alone are not authorization. Use CSRF/origin protection for mutations and HTTPS Secure cookies in production. A shared demo invitation gate can limit anonymous access if agreed; this is separate from account management.

No credentials or arbitrary provider URLs accepted from untrusted browser input. Operators configure endpoints; restrict model endpoint routing to explicit providers or operator-approved local servers. Strip secrets and signed URLs from logs. Treat video text/transcripts as untrusted content that cannot instruct the pipeline to execute tools.

Bound bytes, decoded duration, dimensions, frame count, scratch disk and processing time. Suggested starting upload policy: 300 MB, 180 seconds, maximum 3840 pixels per axis; verify actual Foxelli files before accepting these defaults. Stream uploads instead of buffering them in API RAM. Parse media in a non-root process with resource/time limits and no shell interpolation of filenames. Permit only supported local-file inputs, not user-supplied network playlists.

Delete temporary uploads on validation failure. Proposed original/derived retention is seven days, subject to decision D05. Deletion cancels new work, fences stale writes, removes local/GCS objects and requests provider-file deletion where supported; backup/provider retention limits must be disclosed. Never expose a public media bucket.

## Source layout

The following directories are planned; only docs and the research skill exist now.

```text
apps/web/                     Next.js application
services/backend/fravli/      API, worker and shared Python domain package
  api/                        HTTP schemas and access controls
  pipeline/                   extraction, comparisons and verification
  providers/                  typed capability-aware adapters
  storage/                    filesystem and eventual GCS implementation
  jobs/                       leases, checkpoints and dispatch
  evals/                      private-dataset evaluation CLI
config/                       profile examples and prompt versions
infra/gcp/                    release/deployment specifications
scripts/                      verified setup, smoke, backup and deployment tools
tests/                        unit, contract, integration and browser tests
data/                         ignored videos, labels and local artifacts
documents/                    blueprint and progress
.agents/skills/                reusable research/design skill
compose.yaml                  local services (planned)
compose.gcp.yaml              standalone production Compose (planned)
.env.example                  safe configuration example (planned)
```

Production Compose is standalone to avoid accidentally retaining local exposed ports or bind mounts through override merging. Build images once, run migrations as an explicit one-shot service, and verify both ARM64 local and AMD64 deployment paths before claiming portability.

## 🔌 Connections needed

| Item | Why pending | Input | Verification |
|---|---|---|---|
| Real media | No examples available | Annotated Foxelli clips | Sampling, identity and lip-sync coverage |
| Runtime profiles | No models connected | Endpoint/model access | Adapter modality and schema tests |
| Retention/access | Proposed only | Operator decisions | Isolation, expiry and deletion checks |
