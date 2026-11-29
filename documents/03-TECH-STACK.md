# Stack, model profiles and cost

> M1 implementation note (2026-11-29): see [current runtime and handoff](milestones/M1.md) and [service contracts](../services/README.md). This document also describes target M2/M3 behavior; implemented sampled-frame baseline, fixture tests and planned quality/release work must remain distinct. Source is currently in `apps/*` and `services/fravli`, with separate container entry points.

**Actual M1 stack:** Next.js 16.4.6 / React 19.3.1 / TypeScript 5.9.3 with plain CSS and Lucide icons; FastAPI 0.135.2 with Pydantic and psycopg; checksummed SQL migrations instead of an ORM/Alembic layer; PostgreSQL 17.7; Caddy 2.10.2; FFmpeg in the media worker. Python dependencies are pinned with hashes, and both frontend lockfiles are committed. The table below retains broader design options; Tailwind, SQLAlchemy and Alembic are not installed in M1.

Status: proposed. A dedicated GCP VM is Mo's selected deployment direction; provider choices below are architect recommendations awaiting real sample tests and credential setup.

## Technology choices

| Layer | Recommendation | Reason / boundary |
|---|---|---|
| Public site + studio | Two Next.js App Router / TypeScript apps, Tailwind and shared design tokens | Independently containerized marketing and product UI; studio uses a seekable review timeline, not an editing engine |
| Product API | FastAPI, Pydantic, SQLAlchemy, Alembic | Owns access, assets and published results |
| Orchestration | Separate FastAPI service with PostgreSQL leased stages and outbox delivery | Durable scheduling/cancellation/budgets; workers use internal contracts |
| Media worker | Python, FFmpeg/ffprobe, PySceneDetect, deterministic crop code | Owns decoding and original-time evidence; independently bounded CPU/RAM |
| Review worker | Python evidence pipeline and typed review tasks | Owns comparisons/verification; asks media worker for additional evidence |
| AI gateway | Separate FastAPI service with thin provider adapters | SDKs, provider secrets, capabilities, schemas and usage stay outside workers |
| Metadata | One PostgreSQL container, product/workflow schemas and separate roles | Explicit ownership without an unnecessary database server per module |
| Media store | Private HTTP service over persistent filesystem storage | Sole owner of media volume; tested streaming, Range, hashing and deletion; future GCS backend |
| Deployment | Docker Compose, Caddy, GCP Compute Engine, Artifact Registry | Same service graph locally/cloud; environment-specific resource/secrets configuration |
| Evaluation | On-demand `evals` container, pytest, contracts and browser E2E | Separate software correctness from editorial accuracy |

The [architecture service table](02-ARCHITECTURE.md#boundaries-and-containers) is authoritative: ten persistent containers, plus on-demand `migrate` and `evals`; local inference is optional. Not every feature needs a service: login is initially an API responsibility, and timeline/inspector are studio components. A service must have its own runtime responsibility and testable interface.

Use lockfiles and pin tested container/SDK/model versions during M1. Do not pick versions by copying historical project templates. Redis, Celery, Kubernetes, vector databases and multi-agent runtime frameworks are not initial dependencies. PostgreSQL provides the durable queue within the orchestrator. The separate build agents in the implementation process are people-facing development roles, not additional production containers.

Separate services add contract tests, outbox/reconciliation work, network failure modes and idle memory. This is the chosen modular product direction, not a promise that it fits Foxelli's original three-day effort or a $15/month VM. Measure the first full graph before committing resource/cost targets. Pin a shared contracts version across the first release; independent deployment is allowed only when compatibility tests pass.

## Recommended first model profile

**Start with paid Gemini Developer API and `gemini-3.8-flash`** for episode context, shot comparisons and candidate verification. Its official model page lists text, image, video and audio input with structured output support. This is a practical first experiment, not evidence that it beats other providers on Foxelli footage. [Model documentation](https://aistudio.google.com/docs/models/gemini-3.8-flash)

Experiment with `gemini-3.1-pro-preview` as an optional verifier for difficult windows. It supports the relevant modalities but is a preview model; keep it out of the required default path until it earns a measurable gain and proves available on the selected account. First compare Flash-only against Flash plus targeted Pro verification. [Model documentation](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-pro-preview)

Use explicit video sampling settings supported by the pinned API. Native video input does not mean every source frame is examined. Preserve the exact endpoint, preprocessing settings and returned model version. [Video documentation](https://ai.google.dev/gemini-api/docs/video-understanding)

Use a paid configuration for confidential sample work and review the provider's applicable data handling settings before sending media. The pricing page distinguishes free/paid data-use treatment; this is not a claim of zero retention. Local-only mode remains available for users who cannot send footage externally. [Provider pricing and data-use table](https://ai.google.dev/gemini-api/docs/pricing)

Later alternatives: OpenAI and Anthropic vision for frame/crop inspection, Ollama for local vision, and a model-specific vLLM adapter for a self-hosted inference server. Do not buy GPU infrastructure before measuring the hosted baseline. Local model size cannot be recommended responsibly until available RAM/VRAM and the sample workload are known; the first local profile should favor a modest vision model with verified image-sequence behavior over a large untested download.

## Adapter contract

Inside `ai-gateway`, a provider adapter exposes:

- `capabilities()` with accepted image/video/audio input, multiple-image behavior, maximum input size, structured-output mode, streaming and cancellation support.
- `preflight(profile)` with configured model existence/access, endpoint reachability, harmless sample modality test and schema validation. Paid calls are explicitly budgeted.
- `analyze(evidence, task, limits)` returning typed observations plus provider/model/version, media/tokens usage, latency and normalized error status.
- File upload/delete handling where the provider requires managed media files.

Capabilities belong to a specific endpoint/model version, not just a provider brand. Persist tested capabilities with the profile. A frame-only adapter receives selected frames and independently derived audio/text only where supported; it cannot claim native temporal/audio coverage. Request-time validation rejects unsupported task/profile combinations, or runs a clearly marked partial review if the operator enabled that mode.

On schema failure, retry once with the validation errors within the same budget; otherwise mark that stage failed. Preserve raw output privately for diagnosis. No free-text-to-JSON guess may fabricate evidence IDs or timestamps.

### Proposed profile format — not yet executable

```yaml
profiles:
  cloud-balanced:
    locality: cloud
    context: {provider: gemini, model: gemini-3.8-flash}
    visual: {provider: gemini, model: gemini-3.8-flash}
    verify: {provider: gemini, model: gemini-3.8-flash}
    audiovisual: {provider: gemini, model: gemini-3.8-flash}
    escalation: null  # Optional Pro experiment, disabled by default
    limits: {review_usd: 2.00, concurrency: 2, deadline_seconds: 600}
    allow_partial: false
  local-vision:
    locality: local_only
    visual: {provider: ollama, model: OPERATOR_SELECTED_VISION_MODEL}
    verify: {provider: ollama, model: OPERATOR_SELECTED_VISION_MODEL}
    audiovisual: null
    allow_partial: true
```

`local-vision` would cover visual frames with an explicit lip-sync/audio limitation until separate local components are connected. It is not an equivalent full-score submission profile. No fallback from `local_only` to cloud. No user-supplied endpoint or API key field on the public site. Cloud profile credentials come from environment/secret references; model IDs are ordinary configuration, not secrets.

## Budget recommendation

Propose a **$0.50 target per one-to-two-minute episode**, a **$2.00 application admission ceiling per review**, and **$30 total for initial model/evaluation experiments**. These are suggested spend controls and optimization targets, not observed costs, provider guarantees or authorization to incur spend. Set a daily demo budget separately before launch. Hosted infrastructure is additional.

As checked on 2026-11-29, the Gemini Developer API Standard table lists these USD rates per million tokens:

| Model / condition | Input | Output including thinking |
|---|---:|---:|
| 3.8 Flash through 2026-12-31 | $0.75 | $3.75 |
| 3.8 Flash from 2027-01-01 | $1.50 | $7.50 |
| 3.1 Pro Preview, prompts <=200k tokens | $2.00 | $12.00 |

Source: [official pricing](https://ai.google.dev/gemini-api/docs/pricing). Refresh prices before implementation and at the listed change date; Vertex/other endpoint pricing is separate.

Illustrative workload only: 100k Flash input + 8k output, plus 30k Pro input + 2k output, would cost about $0.189 at the first/third rows before retries, caching/storage, extra tools, taxes and infrastructure. Actual video tokenization, evidence reuse and candidate count must be measured; this is not a per-video quote.

Before each call, `ai-gateway` asks the orchestrator to atomically reserve a conservative estimated upper bound from the job/deployment budget, including output/thinking limits. Settle against actual usage when available; retain reservations for uncertain timeout charges until reconciled. Stop admitting calls when the reservation would exceed the cap. Exact provider billing can differ; call this an application limit, not a guaranteed invoice ceiling. An unpriced model requires an operator-entered rate or a conservative call/token cap, not an assumed zero cost.

## 🔌 Connections needed

| Item | Why pending | Input | Verification |
|---|---|---|---|
| Gemini paid access | No live calls made | Key in local secrets, actual account access | Modality preflight and baseline |
| Budget | Recommendation only | Approved experiment/demo allowance | Budget exhaustion tests and real cost ledger |
| Local hardware | Unknown | RAM/VRAM and selected runtime | Local model benchmark |
