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

## 🔌 Connections needed

| Item | Why pending | Input needed | Test enabled |
|---|---|---|---|
| Examples | Not supplied in this attachment | Videos + notes | Real evaluation |
| Inference | Not configured | Provider/runtime + budget | Real model smoke test |
| Hosting | Repository selected; application not deployed | Hosting destination | Hosted smoke test |
