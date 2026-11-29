# Implementation plan and architecture updates

Status: design work authorized; application implementation has not started. Mo selected a dedicated VM in a GCP project to be chosen later and asked the architect to recommend inference and budget settings.

## Milestones

| Milestone | Scope | Gate / evidence |
|---|---|---|
| M0 | Finalize product boundaries, model/profile contract, queue/storage design and evaluation rules; obtain sample manifest | Record design acceptance and real missing inputs; no fabricated baseline |
| M1 | Repo scaffold, locked dependencies, Compose, migrations, private uploads, worker leases, playback/proxy, fixture mode, Gemini baseline and minimal UI | Clean-clone run, real review if credentials/media available, failure recovery, browser seek |
| M2 | Shot/character comparisons, detail crops, recurring scenes, temporal/audio inspection, verification, dedup and local image profile | Baseline/ablation counts, false-positive adjudication, capability rejection and cost controls |
| M3 | AMD64 release, dedicated GCP VM runbook/scripts, restricted credentials, backup/rollback, final evaluator report and one-page write-up | External live upload/review/seek; cold restart; rollback/restore evidence; manual approval |

The three-day target is conditional: day one M0/M1, day two core M2, day three M3. Missing samples prevent meaningful accuracy tuning, though deterministic ingestion and UI work can proceed after implementation scope is accepted. Manual gates consume calendar time. Expand the schedule if core accuracy cannot be measured honestly; do not hide the gap with UI polish.

Keep optional scorecards, VBench execution, additional provider integrations, local audiovisual models, advanced identity embeddings, GCS primary storage and Cloud Run migration out of the critical path. M2 local image support can report partial coverage; only a validated full profile should be offered as the scored hosted default. Lip-sync is a core requirement and any remaining gap must be explicit.

## Meaningful checks

- Pure logic: source/clip/proxy time conversion, category/severity validation, dedup, one-to-one matching, budget arithmetic.
- Integration: real FFmpeg decoding, short/VFR/rotated/no-audio clips, lease expiry and stale-writer fencing, atomic stage artifacts, interrupted upload cleanup, cross-session access denial.
- Adapter contracts: valid/invalid credentials, unsupported modalities, malformed output, 429/timeouts, usage accounting and endpoint validation.
- Browser E2E: upload -> progress -> findings -> seek; refresh during review; invalid upload; partial/failure states; no credential leak.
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
| Design acceptance | Blueprint newly drafted | M1 build scope |
| Annotated examples | Not supplied | M2 accuracy evidence |
| Inference access/spend | Recommended, not connected | Live baseline and evals |
| GCP project/domain | Deferred by Mo | M3 deployment |
