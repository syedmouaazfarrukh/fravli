# Foxelli acceptance and coverage audit

Status: December 2, 2026; source/code/read-only runtime audit, not a new quality benchmark. This document aligns the next implementation work with the brief. No model calls, runtime changes or milestone approval accompany this audit. The confidential two-page brief remains in ignored `source/`; customer evidence and model reasoning remain private.

> Subsequent implementation: [episode assessment update](20-EPISODE-ASSESSMENT.md) adds dense/detail frames, direct audio, category ratings and scorer v2. Its first owned live call failed output-schema validation, so the experimental profile is disabled pending repair/revalidation. The diagnosis below preserves the earlier baseline state; it is not a claim that the new quality work has passed.

## Diagnosis

The operational review pipeline works, but reviewer quality is unfinished. Engineering checks do not demonstrate that it finds strategist issues. Filtering unsupported claims can reduce false positives while leaving recall at zero. More application polish does not address Foxelli's acceptance criteria.

The latest saved live run inspected 48 of 175 extracted frames. It generated three candidates; the second pass rejected all three, leaving zero published findings. The private audit records that the second pass found the allegedly missing/obscured details visible in both images. These are model verdicts, not independent human adjudications. No provider error or capacity omission explains that run's empty output. Its two calls report $0.0028727 actual API cost; $0.24 remains allocated by the conservative allowance policy. Neither that allocation nor the inference-stage timer is a measurement of full-review cost or end-to-end latency.

This establishes why the UI is empty. It does not establish whether the generator missed real issues, the verifier rejected any real issues, or both. Those questions require comparison with the source footage and frozen strategist references. The earlier confirmed accessory false positive and subsequent empty results are quality failures, not evidence that the video is clean.

| Area | Actual implementation | Why coverage is limited | Gap against the brief |
|---|---|---|---|
| Character consistency | General visual model over selected stills, followed by bounded same-model candidate checks | Sparse evidence; no reliable within-video character tracking or detailed recurring-appearance comparisons | Face/hair/outfit/age changes can be missed; viewpoint, occlusion and different subjects can cause false claims |
| Continuity | Uniform/scene-cue frame selection and selected comparisons | No comprehensive prop/location/state tracking through the sequence | Cannot systematically distinguish genuine jumps from normal edits or intentional changes |
| Visual defects | Selected downscaled stills | No dense motion inspection or targeted original-resolution detail pipeline | Brief rendering/anatomy/text defects can fall between samples or be too small to see |
| Lip sync | No detector | Mouth motion and synchronized speech are not analyzed | **Core gap:** Foxelli includes lip sync within visual defects, even though our UI lists it separately |
| Audio | Local near-silence and possible digital-clipping checks; separate automatic transcript | These do not judge voice identity, delivery, edit continuity or relative volume transitions | Wrong/missing voice, abrupt cuts and volume jumps are not adequately covered |
| Story | Selected stills plus automatic transcript, restricted to concrete dialogue contradictions | Not a dedicated sequence/editorial assessment | Opening hook, slow stretches and cliffhanger effectiveness are not implemented as requested additional checks |

Source locations: `services/fravli/common.py` (`coverage`, `review_coverage`), `ai_gateway.py` (sampling caps and story prompt), `sampling.py`, `verification.py`, and `audio.py`. Current OpenRouter profile uses `google/gemini-2.5-flash-lite`; provider/model suitability has not been established by a controlled reference-scored comparison. Changing providers alone is not a demonstrated remedy.

The three visual “Partial” statuses are configured capability labels, not calculated accuracy or job-progress percentages. Audio/story labels depend on whether their limited evidence paths ran. Lip sync remains unsupported. A completed job can therefore correctly have partial coverage. Relabeling these as complete would hide missing analysis. A transcript existing is not proof of full story/audio understanding.

## Foxelli's rubric and the evidence we must report

The PDF says assessment uses two unseen episodes and comparison with strategist notes. Its approximately 20% baseline is Foxelli's reported result, not ours. Clear improvement is requested; the PDF does not give a numeric pass cutoff, a normalized weighted-score formula, a timing tolerance, a cost/speed threshold or an extra-credit formula.

| Official area | Weight | Required evaluation evidence |
|---|---:|---|
| Issues found | 40% | Share of strategist feedback identified: original-note coverage plus traceable one-to-one semantic matches, denominators, misses and per-episode/category breakdowns |
| False positives | 25% | Share of emitted notes judged incorrect or not worth acting on; human adjudication, duplicates, additional valid findings and unresolved judgments all visible |
| Approach | 15% | How inspection goes beyond a standard model/prompt; controlled comparisons showing the benefit and failure modes of each change |
| Timecodes | 10% | Correct-event localization, within-tolerance counts and raw/median/max timing error, assessed separately from whether the issue was found |
| Cost and speed | 10% | Actual API cost across all calls/retries, complete wall time, failures and relevant stage times; reservations and hosting costs separately identified |

Matching additional audio/story notes earns extra credit. Interface polish is explicitly not scored. Do not invent a 0–100 episode-quality score or present a home-made weighted sum as Foxelli's official grade. Critical/minor severity is required on output notes, but the brief does not supply a detailed severity rubric or make severity agreement a separate weighted area.

Use the [dataset protocol](15-FOXELLI-EVALUATION-PROTOCOL.md) for private version/hash identity, note reconciliation and adjudication. There are five supplied multi-version episodes, with 95 top-level notes plus one reply on the selected cuts. These are source-note counts, not 95 confirmed atomic defects. All five are calibration data because their notes have been inspected. Keep notes out of inference.

Do not silently remove subjective, editorial, unsupported or difficult notes to inflate the primary score. Preserve coverage of every original note, distinguish fully/partly/unaddressed notes, and expose context-dependent or unresolved interpretations. Objective-defect recall is a useful secondary view, not a replacement for Foxelli's strategist-feedback standard. Explain any compound-note splitting and report original-note and atomic counts together.

For a consistent one-to-one semantic assignment, let G be adjudicated references, S semantic matches, T their correctly timed subset, P emitted notes, A additional actionable notes, F incorrect/non-actionable notes, D duplicates and U unresolved notes. Report `P = S + A + F + D + U`, semantic recall `S/G`, timed recall `T/G`, actionable precision `(S+A)/(P-U)`, and non-actionable-or-duplicate share `(F+D)/(P-U)` with adjudication coverage. Report F and D separately as well. A real issue with an inaccurate timestamp remains a semantic match and a timing failure.

**Resolved engineering gap:** scorer v2 now uses a single semantic assignment and its timed subset, with regression cases and versioned migration. Reference/output adjudication and measured results remain pending. The existing ±1 second timing convention is ours, not Foxelli's. Zero predictions with positive reference count means zero recall; precision/false-positive rate is undefined, not a perfect score. Failed episodes remain in the report and end-to-end denominator. No defensible aggregate benchmark is available yet.

## Definition of done and next sequence

| Gate | Evidence needed | Current state |
|---|---|---|
| Working minimal application | Video-only upload; timecode/category/one-sentence description/critical-or-minor severity; click-to-seek; live URL works for an external reviewer | Local flow built and engineering-tested; manual acceptance and hosted release pending |
| Meaningful perception quality | Reference-scored improvement, false-positive burden, timing accuracy and disclosed coverage; core missing capabilities accounted for | Not demonstrated; lip sync and detailed temporal inspection missing |
| Honest evaluation | Exact versions, all original feedback reconciled, frozen outputs, one-to-one human-adjudicated matches, failures/cost/time retained | Source ledger exists; scorer v2 implemented; full classification and measured comparison pending |
| Submission artifacts | Live link; repository with reproducible README; at most one-page approach/accuracy write-up including failed approaches and misses | Repo/setup docs exist; live link and final measured write-up pending |
| Internal milestone closure | Existing manual-test handoff and Mo's recorded approval | M1/M2 remain unclosed; this audit grants no approval |

The quality gate is not satisfied by 20.1% recall or a working UI. Foxelli asks for clear improvement without specifying a numeric cutoff. Any internal numerical target must be labeled our proposal, not attributed to Foxelli. Audio/story are additional-credit opportunities; lip sync belongs to core coverage. No blanket “video passed” verdict is justified by an empty list.

Recommended next work, in order:

1. Finish a source-aligned strategist-note checklist and human adjudication policy; fix the scorer's semantic/timing split with regression cases. Build a report around the five official rubric areas, not a guessed overall grade.
2. Score immutable existing outputs, including first-pass versus retained predictions, to separate generation misses from verification losses. Use the affected episode as calibration; do not make a holdout claim.
3. Improve the largest measured core gaps: within-video character/object comparisons, original-resolution detail inspection and targeted dense sequences. Compare one change at a time; measure true hits lost as well as false positives removed.
4. Add and validate synchronized audiovisual evidence for lip sync. Implement audio transition/voice checks and a separate editorial story pass for hook, pacing and ending; do not equate transcript availability with completion. Keep all inference video-only.
5. Run the fixed five-cut comparison within remaining authorized allowance, then prepare the one-page results and external upload/seek smoke test for GCP release. The existing $2 lifetime ceiling includes retries and verification; no reset or automatic paid rerun is authorized by this audit.

No additional API connection is needed to classify references or fix the scorer. An Anthropic key would enable a provider comparison, but cannot by itself fill missing evidence or establish accuracy.

## 🔌 Connections needed

| Input | Why needed | Verification enabled |
|---|---|---|
| Human adjudication of supplied notes and predictions | Establish reliable matches/actionability and preserve ambiguity | Measured strategist-note coverage and false-positive rate |
| Offered Anthropic key, if supplied privately | Optional controlled comparison; current OpenRouter is connected | Live Anthropic capability/quality check within the existing budget |
| GCP endpoint after quality work | External reviewer access is not yet deployed | Live upload/review/seek test |
