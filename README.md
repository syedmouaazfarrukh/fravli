# Fravli

**Catch the break in the story.**

Fravli is a proposed AI reviewer for short, AI-generated drama episodes. Upload an episode, receive evidence-backed notes, and click each note to inspect the relevant moment.

> **Design blueprint, 2026-11-29.** This repository contains research and design documents, not a running application. Architecture choices are proposals until recorded as accepted in [DECISIONS.md](documents/DECISIONS.md). Commands labelled **planned** describe the implementation contract and will not run against this documentation-only checkout. There is no live URL or measured accuracy yet.

[Architecture](documents/02-ARCHITECTURE.md) · [Models and stack](documents/03-TECH-STACK.md) · [Evaluation](documents/06-EVALUATION.md) · [Local/GCP runbook](documents/07-OPERATIONS.md) · [Implementation plan](documents/04-IMPLEMENTATION-PLAN.md) · [Research and skills](documents/09-RESEARCH-AND-SKILLS.md)

## What we are building

Foxelli's brief calls for a minimal web application that reviews a video without a script, cast list or other input. Each finding needs a timecode, category, one-sentence description and severity (`critical` or `minor`). Selecting it must seek the player to that moment.

| Review area | Examples | Priority |
|---|---|---|
| Character consistency | Face, hair, clothing or age changing across shots | Core |
| Continuity | Props, location, lighting or time of day changing without explanation | Core |
| Visual defects | Distorted anatomy, rendering artifacts, illegible text, lip-sync errors | Core |
| Audio | Abrupt cuts, level jumps, missing speech, inconsistent voice where evidence supports it | Additional |
| Story | Opening hook, slow passages, ending/cliffhanger | Additional |

Accounts, note editing and episode version management are out of scope. Interface polish is secondary to accurate findings. An empty issue list means **no verified findings under the recorded coverage**, not proof that the video is flawless.

The brief assigns 40% to issues found, 25% to false positives, 15% to approach, 10% to timecodes, and 10% to cost/speed. Its reported roughly 20% baseline is Foxelli's result, not a benchmark we have reproduced. The three annotated example episodes have not been provided; their two unseen assessment episodes must remain unseen during development. The original brief is retained locally in ignored `source/`.

## Architecture recommendation

Use **Next.js + FastAPI + a separate Python worker + PostgreSQL**, packaged with Docker Compose. Use local persistent media storage first. Deploy the same stack to a dedicated GCP Compute Engine VM behind Caddy HTTPS. This keeps local and hosted behavior close while allowing long video-processing jobs to survive browser disconnects.

```mermaid
flowchart LR
    U[Browser: upload and inspect] --> E[Caddy: same origin]
    E --> W[Next.js UI]
    E --> A[FastAPI]
    A --> D[(PostgreSQL: jobs and findings)]
    A --> S[(Media store)]
    P[Python worker] --> D
    P --> S
    P --> F[FFmpeg and shot analysis]
    F --> R[Evidence and review pipeline]
    R --> M[Model adapters]
    M --> C[Configured cloud providers]
    M --> L[Configured local inference]
    R --> V[Verify and timestamp findings]
    V --> D
    A --> U
```

The worker claims jobs from PostgreSQL using leases and writes stage checkpoints. No LLM runs inside an upload request. The browser polls durable job status and can reconnect. The same APIs serve local and hosted users.

Cloud Run is a documented growth option: API/UI services, Cloud Run Jobs for analysis, Cloud Storage for media and Cloud SQL for state. It requires different dispatch and storage adapters; it is not a drop-in place to run the full Compose stack. See [deployment choices](documents/07-OPERATIONS.md#gcp-deployment).

## How Fravli examines a video

1. **Map the evidence.** Validate and probe the video, preserve presentation timestamps, detect shot boundaries, extract representative frames and synchronized audio. Keep original-resolution evidence.
2. **Understand the episode.** Create a provisional episode-local cast and scene map from the footage itself. Record uncertainty rather than forcing every person into a fixed identity.
3. **Compare explicitly.** Inspect both sides of cuts and recurring appearances of the same scene/character. Show the model paired full frames plus detail crops, rather than expecting it to remember every detail from a whole-episode prompt.
4. **Inspect motion and detail.** Examine hands, faces, props and text at useful resolution. Revisit suspected glitches with dense temporal sampling. Use synchronized audiovisual windows for lip-sync; sparse stills cannot prove synchronization.
5. **Challenge each candidate.** Recheck the original evidence and surrounding context. Consider camera motion, occlusion, intentional time jumps and other reasonable explanations. Retain only supported, actionable findings.
6. **Publish exact evidence.** Resolve timecodes from evidence IDs, merge duplicates and return concise notes beside the player. Report omitted or failed review categories explicitly.

A whole-video pass remains useful for context and as an experimental baseline. The added value must be demonstrated through ablations of shot comparisons, crops, temporal inspection and verification, not assumed from having more prompts.

## Model choice without provider lock-in

Choose models through server-side **review profiles**, not hardcoded model IDs. A profile maps roles such as context, visual detail, verification, transcription and audiovisual review to provider/model pairs. The UI offers only profiles that the operator has configured and validated.

| Route | Intended use | Constraint |
|---|---|---|
| Gemini API / separately configured Vertex AI | Native video/audio context and targeted clips where the selected endpoint supports them | Sampling and modality support must be pinned and tested. [Video documentation](https://ai.google.dev/gemini-api/docs/video-understanding) |
| OpenAI vision adapter | Timestamped image sequences, paired frames and crops | Image support does not imply video or audio support. [Vision documentation](https://developers.openai.com/api/docs/guides/images-vision) |
| Anthropic vision adapter | Image comparisons and verification | Validate limits and image handling for the chosen model. [Vision documentation](https://platform.claude.com/docs/en/build-with-claude/vision) |
| Ollama adapter | Local image-capable models | Needs an actual vision model and enough hardware. [Vision documentation](https://docs.ollama.com/capabilities/vision) |
| OpenAI-compatible server, such as vLLM | Self-hosted model endpoint | Compatibility of the HTTP API does not guarantee modality compatibility. [Multimodal documentation](https://docs.vllm.ai/en/latest/features/multimodal_inputs/) |

**Recommendation:** start with paid `gemini-3.8-flash`, test `gemini-3.1-pro-preview` only as optional targeted verification, and add one local image profile before expanding provider coverage. Proposed budgets: $0.50/review optimization target, $2 admission ceiling, and $30 for initial experiments. These are unmeasured planning limits, not authorization to spend. See [current model/pricing evidence](documents/03-TECH-STACK.md). Native-video and frame-only paths must be evaluated separately. Never silently route private local work to a cloud fallback.

“Run locally” has two meanings: the app may run locally while using cloud inference, or both app and inference may stay local. The latter requires suitable models for every enabled modality. A text-only model can discuss a transcript but cannot inspect faces or hands. The starting model is recommended; no live profile or account access has been validated.

## Local setup for Mo and Foxelli — planned

**These instructions become executable at M1.** The listed Compose/configuration files do not exist yet. M1 acceptance requires testing these exact steps from a fresh checkout on a supported machine.

Prerequisites: Git, Docker Engine/Desktop with Compose v2, and either a configured provider key or a reachable local model server. Start by measuring a CPU host with 4 cores, 8 GB allocated RAM and 20 GB free disk for the app/media; this is a provisional sizing target, excludes model weights, and is not a verified minimum.

```bash
# Clone works today; the remaining files/commands are planned.
git clone https://github.com/syedmouaazfarrukh/fravli.git
cd fravli
cp .env.example .env
cp config/review-profiles.example.yaml config/review-profiles.local.yaml
# Configure the selected provider/model, keys, and review budget locally.
docker compose -p fravli up -d --build db
docker compose -p fravli run --rm migrate
docker compose -p fravli up -d --build gateway web api worker
docker compose -p fravli ps
curl --fail http://localhost:18730/api/health/ready
```

Planned entry point: **http://localhost:18730**. Upload an MP4/MOV/WebM within the displayed limits, choose a configured profile if several are available, start the review, then select a finding to seek the video. Browser codec differences are handled by a playback proxy while source timestamps remain authoritative.

A proposed `demo` profile provides clearly labelled fixture results without an API key. It is for setup/UI verification only and must not be presented as AI output or counted in accuracy measurements. The hosted submission must default to a live profile.

```bash
# Planned operational commands; stop only this project.
docker compose -p fravli logs --tail=100 api worker
docker compose -p fravli stop
```

For fully local inference, point the profile to the operator-controlled local endpoint. On Docker Desktop this can use `host.docker.internal`; on Linux use a configured host gateway or a private Compose service. Container `localhost` is not the host's inference server. Hardware, model downloads and modality checks are described in the [runbook](documents/07-OPERATIONS.md#local-operation).

## Hosted use on GCP — planned

Foxelli opens the eventual HTTPS link, uploads an episode and inspects results in the browser. They need neither GCP credentials nor local Docker. The demo operator configures the providers and pays the inference costs; no provider key is sent to browser JavaScript.

Deploy an immutable `linux/amd64` release from Artifact Registry to a dedicated VM with a persistent data disk, a restricted service account, Caddy, backups and application-enforced job/spend limits. Start with one active review. Choose the GCP project, region, VM size, domain and retention window before provisioning. No existing client infrastructure is assumed available.

The runbook covers service accounts, TLS, migrations, smoke checks, rollback and cleanup. A separate GPU inference host is an option if self-hosted model performance justifies its cost. “The app is on GCP” does not mean its model must be hosted by Google.

## How we will measure quality

Keep two outputs separate:

- **Episode assessment:** verified defects, severity, evidence, category coverage and limitations. An optional category rubric may be added only after calibration with human ratings. Do not invent a universal 0–100 video-quality score.
- **Reviewer evaluation:** how well Fravli's notes match human annotations, measured with one-to-one issue matching, precision, recall, timestamp accuracy, runtime and cost.

The [evaluation protocol](documents/06-EVALUATION.md) defines labels, matching, held-out validation, duplicates, human adjudication, baseline comparisons and reproducible run artifacts. VBench is a useful secondary research reference for video-generation dimensions, but its aggregate scores are not a substitute for matching Foxelli's timecoded notes. [VBench](https://github.com/Vchitect/VBench)

No accuracy figures can be supplied until real annotated samples arrive. Functional fixture tests and injected synthetic defects are useful for engineering checks, but neither proves performance on Foxelli's episodes.

## Implementation sequence and decisions

| Milestone | Deliverable | Acceptance evidence |
|---|---|---|
| M0: design and evaluation contract | Accepted architecture, sample manifest, matching protocol, provider experiment plan | Decisions recorded; no invented metrics |
| M1: runnable vertical slice | Upload, durable worker, playback, baseline review, one cloud profile and fixture mode | Fresh-clone setup, restart recovery and player-seek tests |
| M2: review quality and portability | Comparisons, detail/temporal checks, verification, local profile, benchmark report | Real ablations, coverage checks and model contract tests |
| M3: hosted handoff | GCP release, reproducible README and one-page submission write-up | External fresh-upload smoke test, cost limits and rollback verification |

The brief's three-day timebox remains a constraint. Target M0/M1 on day one, core M2 on day two and M3 on day three, conditional on sample/access availability and manual review. Freeze optional providers, scorecards and managed-cloud migration first if time is tight. Read [the plan](documents/04-IMPLEMENTATION-PLAN.md) for gates and the change checklist.

Mo selected a dedicated GCP VM; the project will be chosen later. The next architecture checkpoint should settle model/profile access, cost and latency limits, sample availability, and retention/access settings. At each checkpoint, update [DECISIONS.md](documents/DECISIONS.md) and [PROGRESS.md](documents/PROGRESS.md), then revise the affected architecture, evaluation and run instructions. Implementation is a separate phase; no build milestone is approved by this document.

## Repository and reusable skill

Current content is documentation plus the reusable [AI video app research-and-design skill](.agents/skills/ai-video-app-design/SKILL.md). The [proposed source layout](documents/02-ARCHITECTURE.md#source-layout) is an implementation target, not an inventory of existing code.

On this workspace the skill is installed as `$ai-video-app-design`. It can research an architecture, compare evidence, maintain decisions and prepare an implementation handoff without silently turning a design task into a deployment. Other contributors can copy its folder to their agent's supported skills directory; the skill is not required to run the eventual app.

The [research log](documents/09-RESEARCH-AND-SKILLS.md) records primary sources, reviewed skills, exact installed upstream revisions and known limitations. Source PDFs, customer videos, annotations, secrets, private outputs and local continuity files are excluded from Git. No software license has been selected yet; public visibility alone is not a grant of reuse rights.

## 🔌 Connections needed

| Dependency | Current status / why pending | Needed input | Verification it enables |
|---|---|---|---|
| Foxelli examples and notes | Not received | Three paired episodes and annotations | Real recall, precision and timing benchmark |
| Inference | No live profile configured | Model access, local hardware or provider keys, spend ceiling | Live modality checks, accuracy and cost runs |
| GCP | Design only | Project/billing owner, region, deployment permission, host sizing | Hosted upload/review/seek and recovery tests |
| Domain and access | No domain purchased | Domain/subdomain, reviewer access and retention decisions | HTTPS and private media access checks |
