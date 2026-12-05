# Fravli

<img src="documents/assets/fravli-logo-concept.png" alt="Fravli logo concept" width="360">

**Catch the break in the story.**

Fravli is a video-review studio in development, starting with short, AI-generated drama episodes and growing into a workspace for creators. Upload an episode, receive evidence-backed notes, and click each note to inspect the relevant moment.

> **Status, 2026-12-06.** The **HTTPS demo is deployed and the fixture workflow works**. Operator-funded hosted AI is paused: the first owned-clip smoke reached OpenRouter but failed with insufficient provider credit, confirmed by a read-only account check. No AI result was produced or retried. The cloud ledger retains the $.44 hold, leaving **$4.96 of $5.40**; local historical reservations remain $9.60 with local paid inference disabled, preserving the authorized $15 total. **M2 quality and M3 acceptance remain open.**

**Submitted December 6, 2026:** Mo confirmed sending the demo, repository and access details to Lina. Awaiting Foxelli’s feedback and a funded Anthropic connection for the first end-to-end provider test. Demo credentials are shared privately and are not published in this repository.

**Submission decision:** No further operator-funded AI tests. Foxelli’s key is still pending. A session-private Anthropic connection is deployed in Settings so a reviewer can enter their own key and explicitly start reviews charged to that account; [connection contract and verification](documents/27-SESSION-ANTHROPIC.md). Saving a key makes no provider request and does not prove that inference works. The operator-funded routes remain disabled.

**[Open the hosted demo](https://fravli-35-231-138-104.sslip.io)** · **[Foxelli submission guide](documents/25-SUBMISSION.md)** · **[Verified release evidence and operations](documents/26-HOSTED-RELEASE.md)**. The studio/API use a shared demo login supplied privately. Without your own saved Anthropic key, only free simulated fixture reviews are available. Saving a key enables explicit review requests on your account, but funded-account validation is still pending.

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
| OpenRouter episode adapter (experimental) | Direct audio + context/detail/dense frames + six provisional assessments | $0.44 reservation; owned local smoke passed but five-cut quality failed; hosted attempt blocked by provider credit; paid profiles paused |
| OpenRouter frame adapter (implemented) | Pinned Gemini Flash Lite sampled-frame baseline | $0.24 Lite review reservation for up to two $0.12 calls; shared allowance enforced, no automatic fallback |
| OpenAI vision adapter | Timestamped image sequences, paired frames and crops | Image support does not imply video or audio support. [Vision documentation](https://developers.openai.com/api/docs/guides/images-vision) |
| Anthropic vision adapter | Image comparisons and verification | Validate limits and image handling for the chosen model. [Vision documentation](https://platform.claude.com/docs/en/build-with-claude/vision) |
| Ollama adapter | Local image-capable models | Needs an actual vision model and enough hardware. [Vision documentation](https://docs.ollama.com/capabilities/vision) |
| OpenAI-compatible server, such as vLLM | Self-hosted model endpoint | Compatibility of the HTTP API does not guarantee modality compatibility. [Multimodal documentation](https://docs.vllm.ai/en/latest/features/multimodal_inputs/) |

**Historical experiment, December 2:** the pinned OpenRouter Gemini Flash Lite frame and episode profiles completed the five-cut comparison under the then-authorized **$6 lifetime allowance**, including historical reservations and the owned-clip validation. Later increases culminated in $15; the December 5 cloud allocation below preserves all prior usage rather than resetting it. Local vision is disabled after repeated bounded failures and excessive memory use. See [allowance configuration and error handling](documents/16-DEMO-ALLOWANCE.md) and the [historical local pilot](documents/14-LOCAL-EVALUATION-PILOT.md). The episode profile passed integration validation but failed the measured quality gate; the later session Anthropic connection does not establish improved quality. Native-video and frame-only paths must be evaluated separately. Never silently route private local work to a cloud fallback.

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

On the development installation, local paid inference is now disabled and its cap is fixed at the retained **$9.60** ($7.56 allocated + $2.04 held). The remaining **$5.40** of the authorized $15 total is allocated to the cloud demo; no historical reservation was released. Fresh clones retain a $2 default allowance and disabled live flags until explicitly configured. The episode profile reserves $.44 including its potential visual recheck; Lite frame reviews reserve $.24. These are conservative admission amounts, not actual provider charges or wallet balances.

Local vision remains disabled after memory-pressure failures. Direct Anthropic is implemented and mock-tested; its separate account validation is pending, while the OpenRouter Haiku route has been tested. Optional CPU speech runs separately and releases its model after each request. See [audio/story/Anthropic setup](documents/17-AUDIO-STORY-ANTHROPIC.md), [provider comparison](documents/23-M2-PROVIDER-COMPARISON.md) and [spending controls](documents/16-DEMO-ALLOWANCE.md). Provider keys reach only the AI gateway. Frame profiles send selected images and available transcripts; the experimental episode profile additionally sends direct audio, dense windows and larger detail frames. Strategist labels never enter inference.

Tests and the evaluation CLI are described in [tests/README.md](tests/README.md) and [tools/evals/README.md](tools/evals/README.md). They use the production API; fixture results never count as model accuracy. The [manual test handoff](documents/milestones/M1.md) records current checks and the approval gate.

## Hosted use on GCP

The deployed endpoint is **https://fravli-35-231-138-104.sslip.io**. Trusted HTTPS, public marketing, protected studio/API and Secure/HttpOnly cookies passed. All nine hosted API checks passed again after the session-key release in 46.53 seconds. A real-browser fixture flow passed upload, playback, evidence seeking, reload, themes, mobile layout and deletion with no page errors. Foxelli uses the shared demo login supplied privately; no GCP account or local Docker is required. The server holds provider secrets, and the frontend uses relative same-origin API routes. Settings now provides [session-private Anthropic key entry](documents/27-SESSION-ANTHROPIC.md); other browser BYOK providers remain unimplemented.

**Operator-funded AI reviews are unavailable; personal Anthropic connections remain live-test pending.** One owned two-minute clip reached the review stage, then OpenRouter returned insufficient-credit HTTP 402. A read-only account check confirmed no usable credit; no AI result was produced and no retry was made. Operator profiles are paused. Reviewers can save an Anthropic key in Settings and explicitly authorize reviews charged to that account; saving is not a provider test. A funded-key end-to-end check is still needed. The working fixture demonstrates the application workflow, not reviewer accuracy.

The dedicated `fravli-demo` VM runs in project `marky-513121`, zone `us-east1-b`: `e2-standard-2` (2 vCPU, 8 GB RAM), with a 50 GB balanced persistent disk. Its isolated VPC is also named `fravli-demo`; only web ports 80/443 are exposed publicly, SSH uses IAP, and the VM has no attached service account. Existing MARKY workloads are separate. The VM size is a bounded demo choice; throughput remains to be measured with one active review.

For this deadline release, native `linux/amd64` images were built on the initially empty dedicated VM from source `07ff82d` and frozen to image IDs. All 13 locked images matched AMD64; the 11 running services were healthy and matched the lock, and the five backend source hashes matched. This explicitly departs from the earlier off-host Artifact Registry proposal; it is not a claim that registry-based deployment or a previous-image rollback has already been tested. Named volumes preserve database, media and TLS state across container recreation. Initial recovery passed: a quiesced database dump restored into an isolated scratch database with matching counts, all 279 archived media file hashes matched after restore, and the private off-VM backup payload checksums were verified. Restart checks preserved review/session access, media ranges and allowance. There is no earlier hosted release for a rollback demonstration; stopping the new instance is the fallback. See the [complete release evidence](documents/26-HOSTED-RELEASE.md) and [M3 acceptance record](documents/milestones/M3.md).

The cloud allowance is **$5.40** with **$.44 per review**; the failed smoke retains a $.44 hold, leaving **$4.96**. Local paid inference remains disabled at its preserved $9.60 ledger total. Cloud operator profiles remain paused. Session Anthropic uses the same safety allowance when the reviewer explicitly starts a review; its actual account credit is separate and unknown. The app expiry and scheduled VM stop are **December 13, 2026 at 00:00 UTC**, giving access through December 12. Stopping the VM does not delete retained disks or release its reserved IPv4 address; those can continue to incur charges.

Estimated running infrastructure is **about $1.90/day**, excluding egress, model charges, backups and any applicable credits: 24 × ($0.06701142/hour VM + 50 × $0.000136986/GiB-hour disk + $0.005/hour IPv4). This is an estimate, not a billing cap. Sources: [Compute Engine pricing](https://cloud.google.com/products/compute/pricing/general-purpose), [disk pricing](https://cloud.google.com/compute/disks-image-pricing), [IPv4 pricing](https://cloud.google.com/vpc/network-pricing). Credit balance/eligibility remains unverified, as previously accepted by Mo. The API allowance does not cover infrastructure billing.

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

Mo authorized the dedicated MARKY-project demo deployment for the December 5 deadline while M2 stays open. Hosted access is verified; the immediate blocker is a funded connection and successful bounded live inference; reference-aligned quality improvement and human adjudication remain separate unfinished work. At each checkpoint, update [DECISIONS.md](documents/DECISIONS.md) and [PROGRESS.md](documents/PROGRESS.md), then revise the affected architecture, evaluation and run instructions. M1 implementation is authorized; no build milestone is approved by this document. The [four-agent implementation plan](documents/04-IMPLEMENTATION-PLAN.md#agent-team-and-ownership) assigns a master/integration agent, product builder, marketing builder and independent reviewer. The master follows the nine-step rhythm and stops at the manual-test handoff for Mo’s approval before closing a milestone.

## Repository and reusable skill

Current content includes `apps/marketing`, `apps/studio`, shared Python sources in `services/fravli` with separate container entry points, `migrations`, Compose/configuration, setup scripts, tests, an evaluation CLI, documentation and the reusable [AI video app research-and-design skill](.agents/skills/ai-video-app-design/SKILL.md). The architecture document distinguishes current source locations from the longer-term target.

The visual PDF can be regenerated with `python3 documents/build_blueprint_pdf.py` after installing `reportlab`; this is a documentation utility, not the app. Its narrative is a curated summary: update it alongside the README/contracts and visually inspect the rendered PDF when architecture changes.

On this workspace the skill is installed as `$ai-video-app-design`. It can research an architecture, compare evidence, maintain decisions and prepare an implementation handoff without silently turning a design task into a deployment. Other contributors can copy its folder to their agent's supported skills directory; the skill is not required to run the eventual app.

The [research log](documents/09-RESEARCH-AND-SKILLS.md) records primary sources, reviewed skills, exact installed upstream revisions and known limitations. Source PDFs, customer videos, annotations, secrets, private outputs and local continuity files are excluded from Git. No software license has been selected yet; public visibility alone is not a grant of reuse rights.

The [local evaluation pilot](documents/14-LOCAL-EVALUATION-PILOT.md) records adapter failures/fixes and the transition from substitute research clips to the supplied example package. The latest authorized testing ceiling is **$15 total**, split for deployment into $9.60 retained locally with paid inference disabled and $5.40 for the hosted demo. This does not reset historical reservations or represent a provider-wallet balance.

## 🔌 Connections needed

| Dependency | Current status / why pending | Needed input | Verification it enables |
|---|---|---|---|
| Foxelli examples and notes | Received privately; version alignment and references prepared | Human adjudication after model outputs | Real recall, precision and timing benchmark |
| Inference | Operator routes paused; session Anthropic key entry implemented; $.44 held and $4.96 safety allowance remain | Foxelli enters a funded key in Settings and coordinates a first live check; no operator-funded test scheduled | Real provider integration and quality remain unverified |
| GCP | HTTPS, nine API checks, fixture browser flow and initial restore passed; credits unverified | Future AI validation and manual acceptance; submission proceeds with disclosed limits | M3 acceptance; M2 quality remains separate |
| Domain and access | sslip.io HTTPS, shared demo gate and session isolation verified | Demo login supplied privately | Reviewer access through December 12 |
