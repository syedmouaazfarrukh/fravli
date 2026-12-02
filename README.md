# Fravli

<img src="documents/assets/fravli-logo-concept.png" alt="Fravli logo concept" width="360">

**Catch the break in the story.**

Fravli is a video-review studio in development, starting with short, AI-generated drama episodes and growing into a workspace for creators. Upload an episode, receive evidence-backed notes, and click each note to inspect the relevant moment.

> **Status, 2026-12-03.** The local application and clickable scorecards are implemented, but M2 remains open: the five-cut evaluation failed its quality gate and the bounded Haiku follow-up did not demonstrate improved coverage. GCP is not deployed. The lifetime testing allowance was raised to $15 on December 3 after Mo requested additional review headroom. The dashboard shows the live remaining allowance; historical reservations are preserved. [Latest results, fixes and scope gaps](documents/23-M2-PROVIDER-COMPARISON.md). Fixture mode remains free.

[Visual blueprint PDF](documents/Fravli-Blueprint.pdf) · [Product vision](documents/10-PRODUCT-VISION.md) · [Architecture](documents/02-ARCHITECTURE.md) · [Models and stack](documents/03-TECH-STACK.md) · [Evaluation](documents/06-EVALUATION.md) · [Local/GCP runbook](documents/07-OPERATIONS.md) · [Hosting preflight](documents/13-HOSTING-PREFLIGHT.md) · [BYOK and guest-review plan](documents/12-PROVIDER-AND-DEMO-PLAN.md) · [Implementation plan](documents/04-IMPLEMENTATION-PLAN.md) · [Research and skills](documents/09-RESEARCH-AND-SKILLS.md)

Latest quality correction: [scene-aware sampling, a separate visual check, and the limits still missing](documents/18-VISUAL-QUALITY-CORRECTION.md). A confirmed false positive prompted this change; no validated accuracy claim is made.

**Latest correction:** [why category scores were discarded and the citation-limit fix](documents/24-ASSESSMENT-CITATION-FIX.md). New reviews preserve broader evidence citations; unsupported scores remain withheld.

**Latest build:** six criterion cards explain the provisional 1–5 ratings and Foxelli provenance; the allowance is compact in the top bar and findings use a tabbed inspector. New consistency guards withhold contradictory scores and visual comparisons. These postbenchmark fixes are software-tested, not evidence of improved perception. All 95 original notes remain in the private evaluation ledger; no human-confirmed accuracy or official Foxelli grade is claimed. [Current M2 results and limitations](documents/23-M2-PROVIDER-COMPARISON.md).

Current acceptance audit: [why coverage remains partial, why the latest run retained no findings, and the exact Foxelli scoring/definition-of-done gaps](documents/19-FOXELLI-ACCEPTANCE-AUDIT.md). Quality remains unfinished; capability labels are not benchmark scores.

Local studio layout: demo allowance is available in the top bar; the review panel separates Findings, Transcript and Coverage into tabs. Desktop panels fit the viewport, with detailed notes scrolling inside the panel. This UI change does not alter analysis coverage or accuracy.

## What we are building

Foxelli's brief calls for a minimal web application that reviews a video without a script, cast list or other input. Each finding needs a timecode, category, one-sentence description and severity (`critical` or `minor`). Selecting it must seek the player to that moment.

| Review area | Examples | Priority |
|---|---|---|
| Character consistency | Face, hair, clothing or age changing across shots | Core |
| Continuity | Props, location, lighting or time of day changing without explanation | Core |
| Visual defects | Distorted anatomy, rendering artifacts, illegible text, lip-sync errors | Core |
| Audio | Abrupt cuts, level jumps, missing speech, inconsistent voice where evidence supports it | Additional |
| Story | Opening hook, slow passages, ending/cliffhanger | Additional |

The first Foxelli delivery needs no signup. Mo’s expanded product direction adds a branded light/dark studio, a separate marketing site, and later accounts, a persistent library and creator coaching. AI editing and version management come later; evidence quality remains the first delivery priority. An empty issue list means **no retained suggestions under the recorded coverage**, not proof that the video is flawless.

The brief assigns 40% to issues found, 25% to false positives, 15% to approach, 10% to timecodes, and 10% to cost/speed. Its reported roughly 20% baseline is Foxelli's result, not a benchmark we have reproduced. The supplied example package is now available privately. It contains five episodes with multiple cuts and version-specific strategist notes; the [dataset-specific protocol](documents/15-FOXELLI-EVALUATION-PROTOCOL.md) governs evaluation. These supplied examples are development/calibration data. Any separate unseen assessment episodes remain external holdouts. The original brief is retained locally in ignored `source/`.

## Container architecture

Use ten persistent containers with meaningful service boundaries, running under **Docker Compose `fravli`** on Docker Desktop locally and a dedicated GCP Compute Engine VM after testing. No Kubernetes is required for the initial demo.

![Fravli proposed container architecture with illustrated service icons](documents/assets/fravli-architecture.png)

This illustrated inventory shows deployment boundaries; the [architecture contract](documents/02-ARCHITECTURE.md) specifies actual calls, data ownership and recovery. Only the gateway exposes a normal host entry point. The diagram's domain is an example, not a live URL.

| Container | Owns |
|---|---|
| `gateway` | Caddy routing and hosted HTTPS |
| `marketing` | Public Next.js website at `/` |
| `studio` | Next.js video-review application at `/studio/*` |
| `api` | FastAPI uploads, user/session access and product records |
| `orchestrator` | Durable stage jobs, leases, checkpoints and spend reservations |
| `media-worker` | FFmpeg probing, source-aligned frames/proxies; experimental dense windows and larger detail frames |
| `review-worker` | Evidence validation, bounded same-model visual recheck and experimental category assessments |
| `ai-gateway` | Capability-aware provider adapters and usage accounting |
| `media-store` | Private streamed objects, authorized internal access and Range reads |
| `db` | PostgreSQL; separately owned product/workflow schemas and roles |

Evaluation and migrations run as on-demand containers. Ollama or another local inference server is optional and separately sized. Database/media volumes are persistent data, not extra running services. Workers communicate with the orchestrator rather than receiving database credentials; only the media store mounts the durable media volume. Provider secrets belong in the AI gateway.

The browser uploads through the API. Durable commands reach the orchestrator, media workers prepare evidence, and review workers ask the AI gateway to inspect it. Findings return through the API; selecting one seeks the source-aligned player. Leases, fenced writes, transactional outboxes and idempotent completion handle service restarts. Network isolation, authenticated internal calls and scoped media capabilities protect service boundaries.

This split adds operational work: contracts, health checks, internal authentication and cross-service recovery must be tested. One shared PostgreSQL server with owned schemas is sufficient initially; each service does not need its own database server. The custom filesystem-backed media service must pass upload, Range, deletion and backup tests before release.

Cloud Run remains a future option, requiring dispatch/storage changes; it is not the initial deployment target. See the [runbook](documents/07-OPERATIONS.md#gcp-deployment).

## Studio and brand direction

![Running Fravli studio with owned synthetic sample and labelled fixture findings](documents/assets/fravli-studio-runtime.png)

**Actual local runtime screenshot, using an owned synthetic sample and explicitly simulated findings.** White surfaces, near-black typography and restrained mint accents frame a collapsible sidebar, portrait/landscape player, timeline and right-hand findings inspector. Dark mode and responsive layouts are implemented. Source evidence has individual time buttons. The running apps use an original vector mark; the [earlier design concept](documents/assets/fravli-studio-concept.png) remains available for comparison. See M1 for interaction validation.

Findings are unverified suggestions and may be false. The experimental Story assessment covers hook, pacing and ending with explicit limitations; a separate **Coaching** tab remains planned. Accounts and persistent library belong to the expanded creator product. Marketing has its own container and release responsibility, while sharing brand tokens with the studio. The [design system](documents/08-DESIGN-SYSTEM.md) and [product vision](documents/10-PRODUCT-VISION.md) define states and scope. Image-generation [prompts](documents/assets/PROMPTS.md) are retained for iteration.

## Target review method — M2 quality work

![Illustrated review workflow](documents/assets/fravli-review-flow.png)

M1 currently prepares real source-aligned frames and supports a sampled-image baseline. Shot-aware selection, a bounded second model pass, larger detail frames, short dense windows, direct audio and provisional episode-local observations are implemented. Reliable identity tracking, detail crops and validated full audiovisual review remain gaps. See the [visual quality correction](documents/18-VISUAL-QUALITY-CORRECTION.md) for the actual limits and evidence. The main arrows show logical stage order. Workers claim stages from the orchestrator; the [sequence contract](documents/02-ARCHITECTURE.md#request-and-processing-lifecycle) specifies actual service calls.

1. **Map the evidence.** Validate and probe the video, preserve presentation timestamps, detect shot boundaries, extract representative frames and synchronized audio. Keep original-resolution evidence.
2. **Understand the episode.** Create a provisional episode-local cast and scene map from the footage itself. Record uncertainty rather than forcing every person into a fixed identity.
3. **Compare explicitly.** Inspect both sides of cuts and recurring appearances of the same scene/character. Show the model paired full frames plus detail crops, rather than expecting it to remember every detail from a whole-episode prompt.
4. **Inspect motion and detail.** Examine hands, faces, props and text at useful resolution. Revisit suspected glitches with dense temporal sampling. Use synchronized audiovisual windows for lip-sync; sparse stills cannot prove synchronization.
5. **Challenge each candidate.** Recheck the original evidence and surrounding context. Consider camera motion, occlusion, intentional time jumps and other reasonable explanations. Retain only supported, actionable findings.
6. **Publish exact evidence.** Resolve timecodes from evidence IDs, merge duplicates and return concise notes beside the player. Report omitted or failed review categories explicitly.

A whole-video pass remains useful for context and as an experimental baseline. The added value must be demonstrated through ablations of shot comparisons, crops, temporal inspection and verification, not assumed from having more prompts.

## Model choice without provider lock-in

Choose models through server-side **review profiles**, not hardcoded model IDs. A profile maps roles such as context, visual detail, verification, transcription and audiovisual review to provider/model pairs. The M1 UI marks profiles available when enabled by server configuration; availability is not proof of live validation. Fixture, OpenRouter frames/episode, Gemini frames, Anthropic frames and Ollama frames are implemented. The broader role-based profiles below remain the M2 target.

| Route | Intended use | Constraint |
|---|---|---|
| Gemini API / separately configured Vertex AI | Native video/audio context and targeted clips where the selected endpoint supports them | Sampling and modality support must be pinned and tested. [Video documentation](https://ai.google.dev/gemini-api/docs/video-understanding) |
| OpenRouter episode adapter (experimental) | Direct audio + context/detail/dense frames + six provisional assessments | $0.44 reservation; owned smoke passed but five-cut quality failed; current $0.28 headroom cannot admit another review |
| OpenRouter frame adapter (implemented) | Pinned Gemini Flash Lite sampled-frame baseline | $0.24 review reservation for up to two $0.12 calls under the locally authorized $6 lifetime testing cap; no automatic fallback |
| OpenAI vision adapter | Timestamped image sequences, paired frames and crops | Image support does not imply video or audio support. [Vision documentation](https://developers.openai.com/api/docs/guides/images-vision) |
| Anthropic vision adapter | Image comparisons and verification | Validate limits and image handling for the chosen model. [Vision documentation](https://platform.claude.com/docs/en/build-with-claude/vision) |
| Ollama adapter | Local image-capable models | Needs an actual vision model and enough hardware. [Vision documentation](https://docs.ollama.com/capabilities/vision) |
| OpenAI-compatible server, such as vLLM | Self-hosted model endpoint | Compatibility of the HTTP API does not guarantee modality compatibility. [Multimodal documentation](https://docs.vllm.ai/en/latest/features/multimodal_inputs/) |

**Current experiment:** the pinned OpenRouter Gemini Flash Lite frame and episode profiles completed the five-cut comparison under Mo’s **$6 lifetime testing allowance**, superseding the earlier $2/$3 limits. The allowance includes historical reservations and the owned-clip validation. Local vision is disabled after repeated bounded failures and excessive memory use. See [allowance configuration and error handling](documents/16-DEMO-ALLOWANCE.md) and the [historical local pilot](documents/14-LOCAL-EVALUATION-PILOT.md). The episode profile passed integration validation but failed the measured quality gate; BYOK remains planned. Native-video and frame-only paths must be evaluated separately. Never silently route private local work to a cloud fallback.

“Run locally” has two meanings: the app may run locally while using cloud inference, or both app and inference may stay local. The latter requires suitable models for every enabled modality. A text-only model can discuss a transcript but cannot inspect faces or hands. The installed local models have failed the bounded end-to-end smoke test; the local live profile is disabled pending a reliable runtime. OpenRouter generation outcomes and the failed quality gate are recorded in the [M2 results](documents/22-M2-LIVE-RESULTS.md).

## Run locally

Prerequisites: Git, Python 3 for credential setup, and Docker Desktop/Engine with Compose v2. No Node/Python app dependencies or provider key are needed on the host. The first build downloads pinned dependencies and images. This workstation uses Apple Silicon and Docker Desktop with 8 GB allocated RAM; large or hostile inputs and Linux/AMD64 releases need additional verification.

```bash
git clone https://github.com/syedmouaazfarrukh/fravli.git
cd fravli
python3 scripts/setup.py
docker compose -p fravli build
docker compose -p fravli up -d --wait db media-store
docker compose -p fravli run --build --rm migrate
docker compose -p fravli up -d --wait
curl --fail http://localhost:18730/api/health/ready
```

Setup creates an ignored, owner-readable `.env` with unique credentials and preserves an existing file. Open **http://localhost:18730** for marketing or **http://localhost:18730/studio/new** for the studio. Select **Try a sample** or upload your own MP4/MOV/WebM (maximum 300 MB, 240 seconds). A real decoder creates playback and timestamped evidence. New clones use the free `fixture` profile until a live provider is enabled; connected Anthropic or OpenRouter is selected by default without starting a call. Fixture findings remain explicitly simulated. Select that note or an evidence time to seek. Library access belongs to this browser's seven-day guest session; clearing cookies loses access. It is not an account or a cross-device library.

Results remain **partial**. The [audio/dialogue build slice](documents/17-AUDIO-STORY-ANTHROPIC.md) adds local audio signal checks and optional isolated speech transcription for grounded story review. Sparse stills do not establish lip-sync or complete motion coverage. Live findings, when enabled, are marked `baseline_unverified`. This is an engineering foundation, not a submission-ready accuracy claim.

```bash
# Diagnose or stop only this project. Stop retains videos/database volumes.
docker compose -p fravli ps
docker compose -p fravli logs --tail=100 api orchestrator media-worker review-worker ai-gateway
docker compose -p fravli stop
```

Change both `FRAVLI_HTTP_PORT` and `APP_ORIGIN` in `.env` if the port is occupied. For a local deployment, both `localhost` and `127.0.0.1` work on the configured scheme/port. Hosted deployments require the exact `APP_ORIGIN`; all writes still require the session CSRF token. Do not stop another project's containers.

The OpenRouter adapter is connected locally under the **$6 lifetime testing allowance**, with $.24 frame-review reservations and explicit failures. The enabled experimental episode profile requires $.44 including its visual recheck; only $.28 remains, so another episode review is blocked. Fresh clones retain $2 default allowance and disabled live flags until explicitly configured. Local vision remains disabled after memory-pressure failures. The new direct Anthropic adapter is implemented and mock-tested; Foxelli's offered key and account validation are pending. Optional CPU speech runs separately and releases its model after each request. See [audio/story/Anthropic setup and limitations](documents/17-AUDIO-STORY-ANTHROPIC.md) and [spending controls](documents/16-DEMO-ALLOWANCE.md). Default live flags remain false for fresh clones. Provider keys reach only the AI gateway. Frame profiles send selected images and available transcripts; the experimental episode profile additionally sends direct audio, dense windows and larger detail frames. Strategist labels never enter inference.

Tests and the evaluation CLI are described in [tests/README.md](tests/README.md) and [tools/evals/README.md](tools/evals/README.md). They use the production API; fixture results never count as model accuracy. The [manual test handoff](documents/milestones/M1.md) records current checks and the approval gate.

## Hosted use on GCP — planned

Foxelli opens the eventual HTTPS link, uploads an episode and inspects results in the browser. They need neither GCP credentials nor local Docker. The demo operator configures the providers and pays the inference costs; no provider key is sent to browser JavaScript.

Validate local platform builds and the release on AMD64, then deploy the tested immutable `linux/amd64` release from Artifact Registry to a dedicated VM with a persistent data disk, a restricted service account, Caddy, backups and application-enforced job/spend limits. Start with one active review. Mo selected the existing MARKY GCP project. Region, VM size, HTTPS destination and demo lifetime still need a concrete release plan before provisioning. Existing MARKY workloads must remain untouched. Billing-credit visibility is optional per Mo; credits must not be presented as verified or as an inference allowance.

The runbook covers service accounts, TLS, migrations, smoke checks, rollback and cleanup. A separate GPU inference host is an option if self-hosted model performance justifies its cost. “The app is on GCP” does not mean its model must be hosted by Google.

## How we will measure quality

Keep two outputs separate:

- **Episode assessment:** unverified suggested defects, severity, evidence, category coverage and limitations. Six clickable cards now expose provisional 1–5 model ratings, or Not assessed; these ratings have not been calibrated against human judgments. Do not invent a universal 0–100 video-quality score.
- **Reviewer evaluation:** how well Fravli's notes match human annotations, measured with one-to-one issue matching, precision, recall, timestamp accuracy, runtime and cost.

The [evaluation protocol](documents/06-EVALUATION.md) defines labels, matching, held-out validation, duplicates, human adjudication, baseline comparisons and reproducible run artifacts. VBench is a useful secondary research reference for video-generation dimensions, but its aggregate scores are not a substitute for matching Foxelli's timecoded notes. [VBench](https://github.com/Vchitect/VBench)

The real five-cut comparison has run and failed its quality gate; human-confirmed accuracy figures remain pending explicit match/actionability adjudication. Functional fixture tests and injected synthetic defects are useful for engineering checks, but neither proves performance on Foxelli's episodes.

## Implementation sequence and decisions

| Milestone | Deliverable | Acceptance evidence |
|---|---|---|
| M0: design and evaluation contract | Accepted architecture, sample manifest, matching protocol, provider experiment plan | Decisions recorded; no invented metrics |
| M1: runnable vertical slice + marketing track | Ten containers, branded studio, marketing CTA, upload, durable stages, playback, live baseline and fixture mode | Fresh-clone setup, service contracts, restart recovery and player-seek tests |
| M2: review quality and portability | Comparisons, detail/temporal checks, verification, local profile, benchmark report | Real ablations, coverage checks and model contract tests |
| M3: hosted handoff | GCP release, reproducible README and one-page submission write-up | External fresh-upload smoke test, cost limits and rollback verification |
| M4: creator workspace | Accounts, persistent library, settings and calibrated coaching | Ownership migration, isolation, access and human-rubric tests |
| M5: assisted editing research | Previewable, reversible edits on derived versions | Accepted edit scope, timing integrity, provenance and cost evidence |

Foxelli confirmed submission on Saturday, December 5, with approximately 5–10 test videos of 1–2 minutes. The brief's original three-day timebox is historical, but ten service boundaries and the expanded product are more work than the original minimal app. Treat a three-day submission as a conditional target for the Foxelli slice, not a promise for the entire roadmap. Keep accounts, coaching and AI editing outside that slice; re-estimate after M1 and sample arrival. Read [the plan](documents/04-IMPLEMENTATION-PLAN.md) for gates and the change checklist.

Mo selected a dedicated GCP VM in the MARKY project. The next checkpoint is reliable inference and version-aligned evaluation, followed by hosted access, cost and retention controls. At each checkpoint, update [DECISIONS.md](documents/DECISIONS.md) and [PROGRESS.md](documents/PROGRESS.md), then revise the affected architecture, evaluation and run instructions. M1 implementation is authorized; no build milestone is approved by this document. The [four-agent implementation plan](documents/04-IMPLEMENTATION-PLAN.md#agent-team-and-ownership) assigns a master/integration agent, product builder, marketing builder and independent reviewer. The master follows the nine-step rhythm and stops at the manual-test handoff for Mo’s approval before closing a milestone.

## Repository and reusable skill

Current content includes `apps/marketing`, `apps/studio`, shared Python sources in `services/fravli` with separate container entry points, `migrations`, Compose/configuration, setup scripts, tests, an evaluation CLI, documentation and the reusable [AI video app research-and-design skill](.agents/skills/ai-video-app-design/SKILL.md). The architecture document distinguishes current source locations from the longer-term target.

The visual PDF can be regenerated with `python3 documents/build_blueprint_pdf.py` after installing `reportlab`; this is a documentation utility, not the app. Its narrative is a curated summary: update it alongside the README/contracts and visually inspect the rendered PDF when architecture changes.

On this workspace the skill is installed as `$ai-video-app-design`. It can research an architecture, compare evidence, maintain decisions and prepare an implementation handoff without silently turning a design task into a deployment. Other contributors can copy its folder to their agent's supported skills directory; the skill is not required to run the eventual app.

The [research log](documents/09-RESEARCH-AND-SKILLS.md) records primary sources, reviewed skills, exact installed upstream revisions and known limitations. Source PDFs, customer videos, annotations, secrets, private outputs and local continuity files are excluded from Git. No software license has been selected yet; public visibility alone is not a grant of reuse rights.

The [local evaluation pilot](documents/14-LOCAL-EVALUATION-PILOT.md) records adapter failures/fixes and the transition from substitute research clips to the supplied example package. The latest authorized testing ceiling is **$6 lifetime total**, including historical reservations; hosted visitor allowances remain a separate future decision.

## 🔌 Connections needed

| Dependency | Current status / why pending | Needed input | Verification it enables |
|---|---|---|---|
| Foxelli examples and notes | Received privately; version alignment and references prepared | Human adjudication after model outputs | Real recall, precision and timing benchmark |
| Inference | Five-cut OpenRouter comparison completed; quality failed, $0.28 remains of $6; local models disabled | Offered Anthropic key for a preflighted alternative comparison; any additional headroom requires authorization | Measured review-quality improvement |
| GCP | MARKY project selected; credit balance/eligibility unverified | Region, demo lifetime and sizing; credit visibility optional | Hosted upload/review/seek and recovery tests |
| Domain and access | No domain purchased | Domain/subdomain, reviewer access and retention decisions | HTTPS and private media access checks |
