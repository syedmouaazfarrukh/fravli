# Evaluation protocol

> M1 implementation note (2026-11-29): see [current runtime and handoff](milestones/M1.md) and [service contracts](../services/README.md). This document also describes target M2/M3 behavior; implemented sampled-frame baseline, fixture tests and planned quality/release work must remain distinct. Source is currently in `apps/*` and `services/fravli`, with separate container entry points.

Status: the [five-cut calibration comparison](22-M2-LIVE-RESULTS.md) and [bounded provider follow-up](23-M2-PROVIDER-COMPARISON.md) have completed without demonstrating adequate quality. There is no human-confirmed precision/recall or held-out accuracy estimate. For the received multi-version package, the [dataset-specific protocol](15-FOXELLI-EVALUATION-PROTOCOL.md) supersedes the original three-episode split proposal below. This protocol makes accuracy claims auditable and keeps editorial quality separate from evaluator accuracy.

The [December 2 acceptance audit](19-FOXELLI-ACCEPTANCE-AUDIT.md) maps the official 40/25/15/10/10 weights to evidence and completion gaps. Primary reporting must preserve coverage of all strategist feedback; an objective-only subset cannot replace it. The CLI now implements a unified semantic assignment with a separate timing subset (scorer v2); regression tests cover mistimed matches and ambiguous assignments. Neither coverage badges nor zero findings are quality scores.

## Two different questions

1. **What is wrong with this episode?** Product output: evidence-backed issue notes, severity, time ranges and coverage. The experimental episode profile implements provisional Fravli 1–5 category ratings with evidence and limitations; these still need human calibration. See [the assessment contract](20-EPISODE-ASSESSMENT.md). No composite quality percentage is in MVP scope.
2. **How accurate is our reviewer?** Engineering output: issue recall, precision/actionability, timecode error, severity agreement, runtime and cost compared with strategist annotations.

Video-generation benchmarks such as [VBench](https://github.com/Vchitect/VBench) provide useful consistency and temporal-quality dimensions, but are not the primary acceptance test. Edited episodes intentionally contain cuts, different characters and lighting changes. A generic continuity score can penalize legitimate editing; evaluate selected dimensions within relevant shots and validate correlation with editorial labels before using them.

## Data and annotation contract

Keep supplied media and notes in ignored private storage, separate from inference inputs. Preserve original wording, file hashes and any annotation timestamps. Normalize one record per distinct underlying issue, retaining `original_note_id` and any splitting/adjudication history.

Proposed JSONL record:

```json
{
  "episode_id": "example_01",
  "note_id": "note_007",
  "category": "continuity",
  "start_ms": 12000,
  "end_ms": 13500,
  "description": "A glass disappears across the cut.",
  "severity": null,
  "annotation_time_precision_ms": 1000
}
```

Example only. Do not invent severity, subsecond timing or missing labels. If the source note gives a point, retain a point and its stated precision. Track untimecoded notes separately for semantic recall; do not silently discard them. Split overly broad notes into explicit issues only through a documented human decision.

A dataset manifest contains private file paths, source hashes, label hashes, split role and permitted use. No source URLs, filenames with sensitive content or raw labels belong in the public report. Public reports use anonymous episode IDs and aggregate counts unless sharing is authorized.

## Split and freeze policy

- Use episodes A/B for initial development. Freeze profile, prompts, thresholds and matcher before the first run on C.
- Keep the first C result as validation evidence, even if disappointing. After inspecting C, any tuning makes later C results development results. Label them accordingly.
- Report all three episode results, both pooled counts and per-episode metrics. With three episodes, avoid broad generalization claims or impressive-looking percentile estimates.
- Foxelli's two unseen test episodes remain external holdout data. Do not tune on their annotations or special-case episode hashes.
- During tuning, strategist notes are evaluation-only. Never feed them to the production reviewer, cast extraction or verification prompts.

## Matching predictions to human notes

Build eligible pairs only when they identify the same concrete defect and refer to the same event. Semantic equivalence matters more than matching category names. Report category confusion separately. The initial time rule is within +/-1 second of a point annotation, or intersection with a human-annotated range, adjusted for known annotation precision. This is our disclosed convention, not Foxelli's official tolerance.

Use maximum one-to-one matching after pair eligibility is adjudicated. One generic prediction cannot claim several reference notes. Duplicate predictions do not create additional true positives. The human reviewer resolves ambiguous matches and records a rationale; an LLM judge can suggest pairs but is never the sole authority. Blind the reviewer to method/provider when practical.

Also report semantic matches that failed timing. A note covering the entire episode does not qualify as a precise hit simply because it overlaps everything: require localization to the concrete event, report predicted interval length, and compute onset error independently. For interval references, error is distance to the interval (zero if inside); for point references it is absolute point difference. For continuity findings, choose the later moment that reveals the break, retaining the earlier reference separately.

### Counts and definitions

Let `G` be evaluable reference issues, `P` emitted predictions, `S` one-to-one semantic matches, `T` their correctly localized/timed subset, `A` human-confirmed additional actionable issues absent from the notes, `F` incorrect/non-actionable predictions, `D` redundant duplicates, and `U` unresolved predictions. Classify each prediction exactly once, so `P = S + A + F + D + U`. Scorer v2 retains `M` as an alias of `S`, changing its v1 timed-match meaning; never combine reports without checking their schema/policy version.

| Metric | Definition / interpretation |
|---|---|
| Reference recall | `S / G`; primary issue-finding measure |
| Reference precision | `S / P`; conservative agreement with supplied notes |
| Adjudicated actionable precision | `(S + A) / (P - U)`; report U and coverage of adjudication |
| Incorrect/non-actionable share | `F / (P - U)`; report duplicate share `D / (P - U)` separately |
| Non-actionable-or-duplicate share | `(F + D) / (P - U)`; useful operational burden measure |
| Misses | `G - S`, categorized by sampling, perception, verification and other causes; timing failures reported separately |
| Timed recall | `T / G`; semantic match plus localization and time eligibility |
| Timing | Median/max onset error on semantic matches; numeric within-tolerance and correct-localization rates reported separately |
| Severity agreement | Only on matched notes with a supplied severity label |
| Cost | All billable calls, retries, media input and verification; infrastructure cost separate |
| Speed | Queue wait and processing wall time separately; individual stage timings |

If a denominator is zero, report N/A and the underlying counts. Zero predictions on a clean clip is not 100% recall; precision is undefined. Distinguish “not in the gold notes” from “false”: a newly discovered real defect belongs in A after human adjudication. Quote both original-reference and adjudicated metrics so added annotations cannot inflate the headline silently.

Foxelli's scoring weights do not specify a complete scoring function. Do not invent a weighted score out of incompatible units. The historical 20% result is a comparison point, not our measured baseline.

## Experiments

| Experiment | What changes | What it tests |
|---|---|---|
| B0 native-video baseline | Whole video + concise reviewer prompt, where supported | Local reproduction of the standard approach |
| B0-F frame baseline | Same fixed frame coverage and model as candidate pipeline | Fair baseline for models without video input |
| B1 | Add shot boundaries and explicit comparisons | Whether temporal structure adds true hits |
| B2 | Add high-resolution crops and recurring-scene retrieval | Whether detail/longer-range continuity improves |
| B3 | Add dense motion/audio windows | Brief artifacts and lip-sync coverage |
| B4 | Add verification and deduplication | Precision gain versus recall lost |

Hold the model and evaluation policy fixed within an architecture ablation. Compare providers separately using matched evidence/budgets where possible; native-video and image-only capabilities are not equivalent. Save default sampling behavior for native-video endpoints so changes in vendor preprocessing cannot masquerade as our improvement.

Track all unsuccessful variants and why they failed. Do not build a complex ensemble unless measured gains justify extra latency/cost. Repeat only the leading configuration enough to expose nondeterminism within budget; report range/counts rather than implying deterministic output. Evaluate clean clips and intentionally harmless changes (camera angle, occlusion, time jump) as negative controls. Synthetic inserted glitches test plumbing, not real-world recall.

## Reproducible run artifact

Each private run stores: code commit, dataset and split hashes, profile snapshot, exact provider/model revision, prompt/schema/extractor versions, sample/clip selection, preprocessing transformations, seed/temperature where supported, calls/retries, input/output usage, pricing-table date, wall times, findings, adjudicated pair matrix, thresholds and raw metric numerators/denominators. Never store API secrets.

Cache replay is explicitly marked and excluded from live latency/cost claims. A model/version alias that moves must be recorded as unresolved and revalidated before results are compared. Track inference failures in the run denominator; do not report only successfully reviewed episodes.

The implemented API-driven CLI and scorer v2 are documented in [tools/evals](../tools/evals/README.md). Historical proposed Compose CLI (not implemented):

```bash
docker compose -p fravli run --rm evals run --manifest /data/eval/manifest.json --profile cloud-balanced --split development
docker compose -p fravli run --rm evals score --run /data/runs/RUN_ID --labels /data/eval/labels.jsonl
```

The `evals` service is tooling-only and uses a read-only dataset mount plus a private output mount. It must not be exposed through public production endpoints. Raw reports stay ignored; publish only an approved aggregate report.

`evals run` submits media and review requests through the same product API -> orchestrator -> media/review workers -> AI gateway path used by the studio, in an isolated evaluation deployment or evaluation-owned session. It never imports an alternate in-process review implementation, bypasses cost admission or writes service schemas directly. Record actual pipeline queue and stage timings. Inference submissions contain media and the frozen profile only; gold annotations are read only by `evals score`. Separate run-time manifests from labels and do not mount labels into production review services. Scoring may run offline after immutable predictions are saved. Fixture outputs and replayed calls remain explicitly excluded from live model metrics.

## Acceptance and reporting

Before M2 freeze, agree a minimum recall improvement and tolerable incorrect/duplicate rate using the first sample labels. Current goals are directional: improve on our reproduced baseline, reduce unsupported notes, and localize findings accurately. No numeric pass threshold is yet approved. Proposed performance target: a two-minute episode reviewed within five processing minutes, with a configurable per-review spend ceiling; validate feasibility before promising it.

Engineering acceptance is separate: valid schemas, real evidence references, no cross-session reads, interruption recovery, correct seek mapping, graceful quota/timeouts and bounded spend. These can pass while review quality remains poor.

The submission write-up is at most one page: architecture rationale; what improved; what failed; per-episode matched/total notes and incorrect outputs; timing, speed and cost; remaining misses. List missing category coverage prominently, especially lip-sync. No final “ready” verdict without human inspection and the manual-test gate.

## 🔌 Connections needed

| Item | Why pending | Input | Verification |
|---|---|---|---|
| Reference examples | Received privately; notes are not exhaustive defect gold | Version-aligned runs and adjudication | Real metrics and errors |
| Editorial adjudication | Ambiguous/additional findings need a person | Mo or designated reviewer | Match and actionability audit |
| Live inference and budget | Frame baseline connected; experimental episode profile failed its first live schema check | Remaining-budget approval and validated provider output | Real latency/cost and repeatability |
