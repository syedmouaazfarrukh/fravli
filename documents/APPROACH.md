# Fravli: initial build approach

> Historical first draft, preserved for rationale. The expanded [README blueprint](../README.md) and [decision register](DECISIONS.md) supersede this document where they differ, including the current M0–M3 plan and model recommendations.

Draft for Mo, 2026-11-29. Design hypotheses below are not measured performance claims.

## What wins this task

Foxelli reports that its current single-prompt video reviewer identifies roughly 20% of strategist issues. Scoring weights: issues found 40%, false positives 25%, approach 15%, timecodes 10%, cost/speed 10%. Additional audio and story matches earn extra credit. Two unseen episodes determine their final assessment.

Spend most engineering time on perception and evaluation. Build a small working upload/review/inspect application early, then improve the review engine against evidence. Do not promise an accuracy percentage before receiving the three annotated examples.

## Main idea: give the model better evidence

A whole-episode pass provides context, but is only one input. Construct explicit comparisons, preserve detail, inspect motion and verify suspected defects against the source footage.

### 1. Establish the evaluation before tuning

- Ingest each supplied strategist note into an evaluation-only record: episode, timestamp/range, category, description and severity if provided. Preserve the original notes.
- Run a simple whole-video prompt baseline on the same model to distinguish improvements from model choice. Foxelli's reported 20% is an external reference, not our measured baseline.
- Use two episodes for initial development and keep the third untouched for a frozen first validation. Afterwards report any tuning on the third transparently; three episodes do not establish generalization.
- Match predictions and reference notes one-to-one by the underlying issue and temporal overlap. Human-review ambiguous matches; an LLM judge may assist but must not be the sole authority.
- Report recall (matched reference notes / all reference notes), precision, incorrect or non-actionable predictions, duplicate notes, timestamp error, runtime and cost per episode. A genuine extra issue absent from the notes needs human adjudication rather than automatically being called false.
- Publish counts as well as percentages, per category and episode. Proposed internal timestamp tolerance: +/-1 second or overlap with an annotated issue interval; disclose this convention because Foxelli does not specify one.

### 2. Build a timestamped evidence map

- Probe the upload, validate limits, preserve source presentation timestamps, orientation, resolution, duration and audio timing. Make a browser-playable proxy with an explicit timestamp mapping if necessary.
- Use shot detection plus a low-rate coverage pass throughout the episode. Sample start/middle/end of each shot, frames either side of cuts, and extra frames within long or rapidly changing shots.
- Starting hypothesis: roughly 2 frames/second for broad coverage, supplemented by shot samples. Increase temporal density around suspicious moments. Tune against missed examples; fixed sampling alone can miss brief glitches.
- Keep full-resolution frames locally. Contact sheets help discover candidates; individual crops retain the detail needed to judge faces, hands, props and text.
- Extract audio with exact offsets. Store shot IDs, frame timestamps, crop coordinates and clip ranges so generated notes can only cite actual evidence.

### 3. Run focused review passes

| Pass | Evidence | Intended findings |
|---|---|---|
| Character consistency | Episode-local character references, face/body crops, nearby appearances and selected recurring appearances | Changes in face, hair, age or outfit |
| Continuity | Before/after-cut pairs and revisits to the same scene, including full frames and prop crops | Props moving/disappearing, location or lighting jumps |
| Visual defects | Full-resolution crops plus short motion windows and neighbouring frames | Deformed anatomy, morphing, rendering artifacts and illegible text |
| Audio and lip-sync | Original audio, speech segments and synchronized speaking-face clips | Audible cuts/volume changes, missing speech and supported synchronization faults |
| Story | Episode overview, shot durations, dialogue transcript and ending context | Weak hook, slow stretches or unresolved cliffhanger |

Derive a tentative cast/reference map from the uploaded episode itself. Match using face, body, clothing and scene context, retaining uncertainty. An identity swap must not be hidden by an overly strict face cluster; ambiguous matches should also be compared. Do not claim an external person's identity.

Compare recurring scenes as well as adjacent shots, but retrieve likely related shots rather than comparing every possible pair. Camera angles, occlusion, exposure changes and intentional time jumps are alternative explanations, not automatic errors.

For lip-sync, use temporally dense audiovisual evidence around visible speech. Evaluate an existing audiovisual synchronization scorer only if feasible in the time budget, then validate proposed findings against the original clip. Sparse still images cannot establish synchronization. A transcript alone cannot establish a wrong voice; without a reliable episode-local speaker reference, abstain.

Prioritize the three core categories, including lip-sync within visual defects. Audio/story expansion follows core performance work. Keep explicit coverage limitations for any method that proves unreliable.

### 4. Challenge every candidate

- Every candidate carries a category, tentative timestamp/range, description, proposed severity and source evidence IDs. Cross-shot claims must identify both comparison moments.
- A separate verification pass receives the relevant original frames/clip and enough surrounding context, checks whether the issue is actually visible or audible, and tests plausible intentional explanations.
- Candidate generation favors coverage. Verification favors actionable evidence. Agreement between two prompts is not proof: measure whether this stage actually reduces false positives without suppressing too many real issues.
- Resample the suspicious interval more densely to locate onset. Choose the first clearly visible defective moment or the later shot that reveals a continuity break; keep the earlier reference internally.
- Merge duplicate findings about the same event, validate timecodes against episode duration and enforce critical/minor severity. Never invent precision finer than the evidence supports.
- Proposed severity rubric: critical materially breaks identity, action or comprehension; minor is a localized distracting imperfection. Calibrate this to supplied examples if their notes include severity.

### 5. Control cost and latency

Decode once, cache evidence and review outputs by file hash plus configuration/model/prompt version, batch independent comparisons, and cap concurrency/retries. Only escalate uncertain regions to denser sampling or a more capable model. Establish explicit per-review limits once real provider pricing and measured sample workloads are known.

Log model identifiers, versions, token/media usage, retries, elapsed time and estimated billed cost. Show an honest failed/partial status if limits or provider failures prevent completion. No fabricated output to hide a failed inference call.

## Proposed implementation

- Next.js + TypeScript: one upload view and one review workspace, native video player and a timecoded issue list. Optional evidence thumbnails only if they help inspection.
- FastAPI: validated uploads, job status, review results and media delivery.
- One Python worker with a Postgres-backed job table; local persistent media volume for the take-home. A job survives page refresh; interrupted work has an explicit recoverable state. Avoid adding a distributed queue unless needed.
- FFmpeg/ffprobe for decoding, crops and audio; PySceneDetect for an initial shot-boundary implementation. These are supported primitives, not a claim that they detect editorial errors: [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html), [PySceneDetect detector documentation](https://www.scenedetect.com/api/).
- Environment-switchable model adapter. Select the primary vision/audio model through a small real-data comparison; record its capabilities and pin a supported version at implementation time. Local mode must explicitly report unsupported modalities rather than silently degrading.
- Docker Compose project `fravli`. Provisional host ports: web 18730, API 18731; Postgres internal only. Check ports and record the reservation before launch; never stop other projects.
- Bound upload size/duration, verify decoded media, use randomized storage IDs, keep credentials server-side, limit jobs and clean up retained media. Reviewers need a working link without building an account system.

## Three focused build days

| Day / milestone | Work | Reviewable outcome |
|---|---|---|
| 1 / M0 | Finalize compact specs, ingest samples, evaluation harness, baseline, media extraction and minimal upload/review/inspect path | Baseline report and first end-to-end run |
| 2 / M1 | Shot/character comparisons, detail and temporal inspection, candidate verification, deduplication | Measured comparison with baseline; inspect real findings |
| 3 / M2 | Frozen evaluation, targeted reliability fixes, cost/latency checks, deployment package and submission write-up | Live-demo readiness, repository/run guide, one-page results |

Use the workspace milestone rhythm: autonomous build/review/tests, then a concrete manual-test handoff and Mo's approval before closing each milestone. The schedule is an effort estimate; sample access, provider access and manual-test turnaround affect calendar time. The initial planning documents are intended for the user-selected GitHub repository; deployment and email submission remain separate steps.

Planned documentation before implementation: 00-OVERVIEW, 01-PRODUCT-SPEC, 02-ARCHITECTURE, 03-TECH-STACK, 04-IMPLEMENTATION-PLAN, 05-MILESTONE-RHYTHM, 08-DESIGN-SYSTEM, PROGRESS and M0-M2 milestone records. Keep them brief and tailored to this take-home.

## Validation and experiments

Measure incremental changes: baseline -> shot-aware sampling -> explicit pair comparisons/crops -> temporal verification. Report the recall/precision/time/cost tradeoff for each; remove stages that do not earn their cost.

Engineering checks: variable-frame-rate timestamp mapping, duration bounds, duplicate matching, corrupt/unsupported uploads, provider timeouts, worker interruption, refresh recovery, and upload -> completed findings -> seek in the browser. Benchmark real model results separately from mocked API tests. Final hosted smoke test uses a fresh upload.

The one-page submission must state what was tried and failed, actual per-example issue counts, remaining misses, cost/runtime and how the system differs from the baseline. Do not invent failed experiments or performance numbers in advance.

## Known risks and missing inputs

The brief alone contains neither the three videos nor their annotations nor a visible download link. Real accuracy work depends on obtaining them. Tiny datasets encourage overfitting; verification can reject valid subtle issues; face matching can fail under stylized generation; very short glitches need dense sampling; audio synchronization and narrative quality are harder to judge consistently. Track these as measured limitations, not blanket claims of coverage.

## 🔌 Connections needed

| Item | Why pending | What to connect | Mock -> live verification |
|---|---|---|---|
| Foxelli examples and notes | No benchmark assets supplied here | Three paired media/annotation sets | Evaluation against human notes |
| Model runtime | Provider and budget not selected | Vision/audio-capable API or suitable local runtime | Real inference, cost and latency tests |
| Deployment | Git destination selected: `syedmouaazfarrukh/fravli`; no live application | Approved hosting | External review flow and clean-clone reproduction |
