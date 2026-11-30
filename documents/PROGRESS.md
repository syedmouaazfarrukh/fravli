# Fravli progress

## 2026-11-29: planning session

- Created the new Fravli product folder.
- Read both pages of Foxelli's brief, including visual inspection.
- Preserved the PDF locally under `source/`; excluded confidential source materials from future Git tracking.
- Drafted an evidence-driven approach, evaluation protocol and three-day implementation sequence.
- Asked where to find the three example episodes and strategist notes.
- No implementation, benchmark results, remote repository, deployment or milestone approval.

Next: Mo reviews the approach; locate sample assets; then prepare the compact implementation doc set and start M0 under the agreed scope.

2026-11-29 update: Mo confirmed Foxelli did not send the three example episodes or strategist notes. Drafted a short email for Mo to request them from Lina; no email sent. Sample-dependent benchmarking remains pending.

2026-11-29 naming decision: Mo selected **Fravli** and requested the folder be prepared. Renamed the existing project folder in place, updated product references and the proposed Compose name to `fravli`, and preserved the original PDF and planning documents. Added project startup guidance in AGENTS.md. The exact `fravli.com` domain had no registry record during this session's RDAP/WHOIS checks; no domain was purchased and no trademark clearance was performed. Naming is approved; implementation milestones remain unapproved.

## 2026-11-29: repository setup

Mo selected `https://github.com/syedmouaazfarrukh/fravli.git`. Verified the remote is empty and public. Initial planning commit `46da600` was pushed to `main`; local HEAD and the live remote ref were verified identical. Confidential source materials and local assistant continuity files are excluded from tracking. No application tests apply to this documentation-only setup.

## 2026-11-29: research and architecture blueprint

Mo requested a system-architect blueprint, a proper README, local and GCP run paths, model portability, video/reviewer evaluations, useful skills and a reusable research/design skill. Mo selected a dedicated GCP VM in a project to be chosen later and delegated the model/budget recommendation.

Created the README entry point and compact product, architecture, stack, milestone, evaluation, operations, UI and research docs. Recommendations: Gemini 3.8 Flash first, optional Pro Preview verifier experiment; $0.50/review target, $2 admission limit and $30 initial experiment allowance, all pending actual access/measurement and spending authorization. No model API was called.

Created the portable `ai-video-app-design` skill and installed pinned `webapp-testing` and `security-best-practices` helpers locally. Captured sources, capability boundaries, job recovery, evidence/timestamp handling and the update checklist. Preserved the initial approach as historical rationale.

All application commands are explicitly planned. No app code, Compose runtime, deployment or real benchmark exists. Samples are still missing. Next: review/accept remaining design choices, connect the sample and inference inputs, then start M1 under the milestone rhythm. Validation completed: custom skill validator passed; 16 Markdown files and 34 relative links checked; three JSON/YAML examples parsed; all three architecture diagrams passed Mermaid parsing; original PDF bytes unchanged; confidential media, credentials and local continuity files remain ignored. No application or live-model tests were run because the implementation does not exist.

## 2026-11-29: container architecture and visual product direction

Mo requested separate container responsibilities, a public marketing container, illustrated architecture, logo/studio design and a four-role implementation team. Revised the proposal to ten persistent services: gateway, marketing, studio, API, orchestrator, media worker, review worker, AI gateway, private media store and PostgreSQL. Evaluation/migrations remain on-demand; local inference is optional. Local Docker Desktop and dedicated GCP VM now share this service topology, with separate environment data/secrets and platform-specific release verification.

Added requested light/dark studio direction, collapsible sidebar, portrait/landscape canvas, timeline and evidence inspector. Preserved Foxelli's guest upload/review/seek slice. Accounts/library/coaching are requested expansion; AI editing is later. Recorded master, product, marketing and independent reviewer responsibilities under the existing nine-step milestone rhythm; no application build started.

Generated four project assets with the built-in image tool: logo concept, studio concept, container inventory and logical review flow. Saved prompts and created a six-page visual blueprint PDF with its regeneration utility. Visuals are design concepts with illustrative data, not working screenshots or accuracy evidence. Used architecture/product delegates and an independent design reviewer. Fixed all four review findings: partial coverage semantics, database readiness before migrations, evaluation through production services, and durable provider-resource cleanup including crash gaps.

Validation: 18 Markdown files, 60 local links, three JSON/YAML examples, two Mermaid diagrams and the reusable skill validator passed. All six PDF pages rendered and were visually inspected; four image assets were inspected. Original source PDF remains byte-identical and ignored; credentials, media and continuity remain excluded. Runtime, live video-review model and deployment tests do not apply yet. Next: use Mo's visual/architecture feedback for the implementation handoff, then run M1 under the agreed rhythm; actual accuracy awaits the missing sample set.

## 2026-11-29–30: M1 local implementation and manual handoff

Mo authorized implementation after the container/visual blueprint. Built the ten-service Compose application, separate marketing/studio Next.js apps, original SVG mark, real FFmpeg source-aligned evidence/playback, private guest sessions, durable jobs/leases/outboxes, cancellation/deletion, fixture and opt-in Gemini/Ollama image adapters, and an API-driven evaluation CLI. Master, backend, marketing and independent reviewer roles worked in parallel with separate file ownership.

Validation: 34 unit/contract/decoder tests plus eight real gateway API integration tests passed; browser upload/evidence/seek/playback/reload/theme/responsive flow passed; evaluation container used fixture mode with zero provider calls. Actual media-worker SIGKILL recovered after the natural lease expiry with a new fence, stale heartbeat rejection and one published result. Schema isolation, durable media tombstones and deletion retries were checked. Clean source export with fresh credentials/empty volumes passed the startup/migration and eight API tests using the existing Docker cache. Stopping its marketing container preserved studio/API access. Temporary test resources were removed; the main ten containers remain healthy on localhost:18730.

Runtime screenshots and portable tests are retained; [M1 handoff](milestones/M1.md) records detailed evidence, audit fixes, limits and manual steps. README/local runbook now contain executable instructions and distinguish implemented baseline from target architecture. The visual PDF remains the design reference. The private brief, real media/annotations, `.env` and local continuity remain ignored. No cloud deployment, live inference call or real accuracy measurement occurred.

M1 is **awaiting Mo's manual test**, not closed or tagged. Live adapter validation is separately pending access/authorization; real benchmark work still needs Foxelli examples and strategist notes. Accounts, cross-device library, coaching and AI editing remain later milestones. Next: address Mo's local review, connect the missing inputs, and advance through the existing approval rhythm.


## 2026-11-30: upload 403 correction

Mo's manual upload used `http://127.0.0.1:18730`, while APP_ORIGIN was `http://localhost:18730`. Reproduced `/api/assets` returning 403 with “Request origin does not match this deployment”. The API now allows these two explicit loopback names on the configured scheme/port only when configured for a local deployment. Hosted origins remain exact; session ownership and CSRF validation are unchanged. No wildcard or request-derived host trust was added.

Rebuilt/recreated only the API and verified its running allowlist. Independent code review found no blocker. Three origin regression tests (16 subcases), the full 37-test unit/contract/decoder suite, all eight real API tests through 127.0.0.1, and browser upload/review/playback flows through both local names passed. The first numeric-host browser run timed out during concurrently launched upload suites; the isolated rerun passed. Run browser suites sequentially to avoid contention with the single upload slot. M1 still awaits manual acceptance; live inference remains disabled.

## 2026-11-30: first live-provider connection preparation

Mo asked to proceed after the next-step handoff. Added `scripts/connect_gemini.py` for hidden-terminal key entry into ignored, mode-0600 `.env`, preserving other configuration; it does not enable live calls or restart containers. Added the operator-only `fravli.provider_check` command, which checks Gemini model metadata through the AI gateway image without generation or media upload. Added the exact connection, pilot budget and live-review rubric in [First live review](11-FIRST-LIVE-REVIEW.md). The recommended first pilot reserves $2 per review against a $2 daily admission budget; this is not a provider invoice guarantee or enabled spending authorization.

Validation: all 43 unit/contract/decoder checks passed (47 subtests); eight integration checks skipped because this run did not select the real-stack fixture suite. Six new setup tests cover credential preservation/permissions, invalid input/symlink rejection, noninteractive/echo-fallback refusal, metadata-only HTTP and error redaction. The Docker one-off built successfully and returned the expected `missing_key` / zero generation calls / no uploaded media; all ten running services remained healthy. Independent review found no blockers; its suggestions to reject dot-segment model IDs, require list-valued generation methods and test hidden-input failure were applied. No provider credential is currently configured, no provider request was sent, and no live flags or budgets were changed. M1 remains unclosed; this prepares the existing adapter, not the M2 quality pipeline.

## 🔌 Connections needed

| Item | Why pending | Input needed | Test enabled |
|---|---|---|---|
| Examples | Not supplied in this attachment | Videos + notes | Real evaluation |
| Inference | Not configured | Provider/runtime + budget | Real model smoke test |
| Hosting | Repository selected; application not deployed | Hosting destination | Hosted smoke test |
