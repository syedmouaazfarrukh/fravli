# Implementation plan and architecture updates

> M1 implementation note (2026-11-29): see [current runtime and handoff](milestones/M1.md) and [service contracts](../services/README.md). This document also describes target M2/M3 behavior; implemented sampled-frame baseline, fixture tests and planned quality/release work must remain distinct. Source is currently in `apps/*` and `services/fravli`, with separate container entry points.

Status: M1 local foundation is implemented and awaiting manual acceptance. Mo selected the existing MARKY GCP project on 2026-11-30 and authorized hosting/provider/evaluation preparation. Exact credit eligibility and hosted release remain unverified; see [hosting preflight](13-HOSTING-PREFLIGHT.md) and [provider/demo plan](12-PROVIDER-AND-DEMO-PLAN.md).

## Milestones

| Milestone | Scope | Gate / evidence |
|---|---|---|
| M0 | Finalize product boundaries, model/profile contract, queue/storage design and evaluation rules; obtain sample manifest | Record design acceptance and real missing inputs; no fabricated baseline |
| M1 | Ten-service Compose scaffold, contracts/migrations, private uploads, leased media/review stages, AI gateway, playback/proxy, fixture/live baseline, light/dark studio shell and independent marketing track | Clean-clone run, real review if credentials/media available, per-service failure recovery, routing/static assets and browser seek |
| M2 | Shot/character comparisons, detail crops, recurring scenes, temporal/audio inspection, verification, dedup and local image profile | Baseline/ablation counts, false-positive adjudication, capability rejection and cost controls |
| M3 | AMD64 release, dedicated GCP VM runbook/scripts, restricted credentials, backup/rollback, final evaluator report and one-page write-up | External live upload/review/seek; cold restart; rollback/restore evidence; manual approval |
| M4 | Requested creator accounts/signup, persistent library, account/theme settings and optional hook/pacing coaching | Auth/session ownership transition, isolation, account recovery and calibrated human rubric; Foxelli guest flow still usable |
| M5 | Research and scope assisted editing; implement only accepted reversible edit types | Preserve original, preview derived version, time mapping, provenance, undo and bounded spend; no unsupported repair claims |

The original three-day target is conditional and applies to the Foxelli submission slice, not this expanded roadmap. Ten runtime services require more contract and recovery work than the former single-worker design. Re-estimate after M1 and the arrival of real sample files; do not promise the full product in three days. The supplied examples are now available for version-aligned evaluation; reliable inference and adjudication remain the next evidence gates. Manual gates consume calendar time. Do not hide accuracy gaps with UI polish.

## Agent team and ownership

The requested implementation team has four roles. This design pass used architecture and product-design delegates; it did not start application builds. Once implementation begins, the master owns integration and the rhythm. Use one active milestone with a parallel marketing track, not four unrelated product plans.

| Role | Owns | Outputs and boundaries |
|---|---|---|
| Master / integration | Scope, contracts, dependency order, shared tokens, Compose/release integration, progress and handoff | Assigns disjoint paths or isolated worktrees, integrates changes, runs steps 1–9; records acceptance without self-approving |
| Product build | `apps/studio`, service implementation and domain tests within assigned milestone | Implements the upload-to-result vertical slice, service contracts and evidence pipeline; coordinates shared schema changes with master |
| Marketing build | `apps/marketing`, marketing-specific assets/content/tests | Builds public site independently, shares approved logo/tokens, links to `/studio/new`; no unsupported performance claims or separate backend/database |
| Review / test | Independent review reports and agreed integration/E2E/eval harness paths | Checks correctness, recovery, privacy, observability, performance and UI behavior; supplies findings and reproducible evidence, not automatic approval |

The master publishes API schemas, routes, service names and design tokens before concurrent coding. The product builder owns service internals; master owns Compose/infra so two agents do not overwrite the same configuration. Reviewer changes to builder-owned files are coordinated. Before merging each contribution: inspect its diff, reconcile contracts and run the relevant checks. Reuse roles for specialist reviews sequentially when the concurrency limit prevents extra agents.

M1 order: (1) freeze service/API/media contracts and folder ownership; (2) scaffold all services with honest health states and no simulated AI labelled as real; (3) integrate upload, media preparation, fixture playback and durable job recovery; (4) connect one live profile and findings-to-seek path; (5) integrate marketing, theme and responsive shell; (6) independently review and test; (7) hand Mo the exact manual-test flow. Build one complete thin path before adding more review prompts.

The canonical nine-step rhythm is summarized in [05-MILESTONE-RHYTHM.md](05-MILESTONE-RHYTHM.md). Steps 1–6 run autonomously for the active scope. Step 7 is a concrete manual-test handoff; step 8 is Mo's explicit approval; only then close/tag at step 9. Marketing can receive iterative feedback without falsely closing a product milestone. No email or external message is part of the default rhythm; send one only when explicitly instructed.

Keep optional scorecards, VBench execution, additional provider integrations, local audiovisual models, advanced identity embeddings, GCS primary storage and Cloud Run migration out of the critical path. M2 local image support can report partial coverage; only a validated full profile should be offered as the scored hosted default. Lip-sync is a core requirement and any remaining gap must be explicit.

## Meaningful checks

- Pure logic: source/clip/proxy time conversion, category/severity validation, dedup, one-to-one matching, budget arithmetic.
- Integration: real FFmpeg decoding, short/VFR/rotated/no-audio clips, lease expiry and stale-writer fencing, atomic stage artifacts, interrupted upload cleanup, cross-session access denial.
- Service contracts: orchestrator outbox replay, stage claim/heartbeat/completion, media capability scope and Range reads, budget reservation/reconciliation, independent service restarts and timeout/deletion races.
- Adapter contracts: valid/invalid credentials, unsupported modalities, malformed output, 429/timeouts, usage accounting and endpoint validation.
- Browser E2E: upload -> progress -> findings -> seek; refresh during review; invalid upload; partial/failure states; no credential leak.
- Product/marketing: route and static-asset separation, both themes, keyboard navigation, narrow-screen review, portrait/landscape fit and no marketing failure blocking studio routes.
- Live evaluation: annotated episodes, negative controls, matched baseline/ablation, human adjudication, latency/cost and coverage report. Mocks do not satisfy this gate.
- Deployment: built-image import, migrations, health/heartbeat, private media, real external review, restart and rollback/restore checks.

## What must be updated as architecture is finalized

| Trigger / decision | Files to update | Evidence needed before changing status |
|---|---|---|
| Hosting topology/project | README, DECISIONS D01, operations, eventual infra files | Selected project/region, sizing and dated estimate |
| Primary model or API version | Stack/profile docs, DECISIONS D02, provider contract and pricing table | Capability preflight + same-data benchmark |
| Review budget / sampling | Stack, architecture, eval protocol, DECISIONS D03 | Actual usage and miss/false-positive changes |
| Example assets arrive | Private manifest, eval plan, PROGRESS | File/label hashes and split assignment |
| Retention/access change | Architecture, operations, DECISIONS D05 | Explicit policy and isolation/deletion tests |
| Queue/storage design change | Architecture, operations, DECISIONS D06 | Recovery/load results and migration plan |
| Service or route boundary | README diagram/PDF, architecture, stack, runbook, D11 and future Compose/contracts | Cross-service compatibility, credential scope and recovery evidence |
| Brand or studio interaction | Design system, concepts/prompts, marketing/studio tokens and PDF | Mo's visual feedback plus actual accessibility/browser checks |
| Expanded feature phase | Product spec/vision, milestones and D13 | Accepted behavior, identity model or editing requirements |
| Local model selected | Stack, runbook, coverage table | RAM/VRAM measurements and supported modalities |
| Milestone implemented | README status/commands, PROGRESS, milestone handoff | Current tests and actual runnable files |
| Deployment completed | README live link, operations and PROGRESS | Fresh upload from external browser and release digest |
| Evaluation revised | Evaluation report, source hashes and one-page submission | Frozen configuration, match decisions and counts |

Keep per-decision status `proposed`, `accepted`, `implemented` and `validated` distinct. Record who accepted it and when; a completed document does not imply approval of code. Preserve prior benchmark artifacts when methods change.

## Progress updates to Mo

At meaningful checkpoints report: what changed, evidence obtained, recommendation, unresolved input and next action. Continue these updates during active work. No scheduled monitoring or automatic notifications have been created; future-turn updates use the project decision/progress records and reusable skill.

Before implementation, present the concrete blueprint and remaining choices. Once scope is accepted, run the [milestone rhythm](05-MILESTONE-RHYTHM.md), then hand over exact local commands, UI steps, expected results and a pass/fail rubric. End each handoff with connections needed and any real blockers.

## 🔌 Connections needed

| Input | Why pending | Enables |
|---|---|---|
| M1 manual acceptance | Build authorized and implemented; Mo has not tested it yet | Milestone closure |
| Annotated examples | Received privately; version-specific evaluation preparation underway | M2 accuracy evidence after real runs/adjudication |
| Inference access/spend | Recommended, not connected | Live baseline and evals |
| GCP billing visibility/domain | Project selected; remaining credit and HTTPS destination unverified | M3 deployment |
