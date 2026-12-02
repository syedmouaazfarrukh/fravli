# Episode assessment implementation and validation gate

**Current status:** the later owned validation passed and the five-cut comparison ran under the authorized $6 lifetime cap, but review quality failed. See [M2 live results](22-M2-LIVE-RESULTS.md). Earlier failed-smoke/budget statements below are historical.

Status, December 2, 2026: implementation and offline/browser checks complete for this slice. **The first real episode-profile call failed output-schema validation. The experimental profile is disabled locally.** This is not a successful live review, an accuracy improvement or M2 acceptance. No automatic retry or budget reset was made.

> Follow-up: [M2 validation checkpoint](21-M2-VALIDATION-HANDOFF.md) records the reproduced abstention/schema fix, record isolation, decoded-audio bounds, complete note inventory and recovered provider cost. Live revalidation is still pending.

## What changed

Six compact cards sit above the review workspace. Each opens the criterion, Foxelli provenance, provisional rating rationale, checked dimensions, limitations and source evidence. Evidence seeks the original video; related findings remain accessible. Existing/fixture reviews have no invented scores. The header allowance disclosure and Findings/Transcript/Coverage tabs preserve the earlier UI improvements.

| Criterion | Implemented experimental input/check | Remaining limitation |
|---|---|---|
| Character consistency | Model-generated episode-local character observations and comparisons of recurring faces/hair/outfits/age | Selected appearances, no validated identity tracker; viewpoint and occlusion remain difficult |
| Continuity | Model-generated recurring prop/location/state observations and comparable moments | No exhaustive object tracking or knowledge of intended cuts |
| Visual defects | Context frames, up to 8 larger frames (1920px maximum, never upscaled), and short ordered dense sequences | Larger whole frames, not targeted crops; brief/fine defects can still be missed |
| Lip sync | Synchronized source audio plus up to three one-second windows at 8fps; four distinct frames in one window required for a claim | Experimental model judgment, not a calibrated phoneme/viseme alignment detector; most of the episode is not inspected densely |
| Audio | Direct source audio with prompted abrupt-cut, level-transition and unexplained voice-change assessment | Not calibrated speaker identification; absent/wrong script cannot be inferred without context; ASR can be wrong |
| Story | Episode-local hook, pacing and ending/cliffhanger rubric using sequence, dialogue and direct audio | Subjective, no wider episode context or approved creative intent |

Character/continuity comparisons must cite distinct source moments. All source IDs are grounded in the actual transmitted evidence. Visual candidates receive the existing bounded same-model second pass; rejection also withholds the related category rating. This is not independent human validation. Audio, story and lip-sync judgments remain explicitly provisional. The model's private character/continuity observations are audit material, not persistent identity tracks.

The `openrouter-episode` profile sends at most48 images total: up to24 dense frames,8 detail frames and remaining broad context. Audio is aligned mono16kHz WAV, bounded to240 seconds/8MiB. Optional tiny CPU speech stays isolated; no local vision model is loaded. It shares the existing API → orchestrator → media/review workers → AI gateway path. Old image-only profiles retain their modality boundaries.

## Rating contract and Foxelli provenance

`fravli-editorial-1-to-5-v1` is **Fravli's provisional rubric**, not Foxelli's grading system:

| Rating | Meaning within the assessed evidence |
|---|---|
| 1 | Major disruptive problems |
| 2 | Substantial problems |
| 3 | Mixed, with meaningful issues |
| 4 | Minor issues |
| 5 | No material issues observed; not proof of perfection |

Each assessed category requires supporting evidence, rationale, checks and limitations. Insufficient/rejected evidence produces `not_assessed` and a null score. `not_applicable` requires affirmative applicability reasoning. Score does not come from counting findings, and there is no aggregate video pass/fail score. Old results are not retroactively rated; a new successful episode-profile review is required.

Foxelli requests character consistency, continuity and visual defects, including lip sync, as core review categories. Audio and story are additional-credit categories. Its **reviewer-evaluation** weights remain separate: issues found40%, false positives25%, approach15%, timestamps10%, cost/speed10%. Neither its numeric pass cutoff nor an overall grading formula is supplied. The UI explains this distinction.

Scorer v2 now uses one maximum semantic assignment and its correctly timed subset, rather than confusing mistimed real findings with unmatched notes. It reports semantic recall, timed recall, adjudicated actionability, duplicates, unknowns, localization and raw timing errors. `M` now aliases semantic `S`, so v1 reports must not be mixed without version awareness. See [evaluation contract](06-EVALUATION.md) and [CLI](../tools/evals/README.md).

## Live result and spending gate

One owned synthetic dialogue clip exercised real extraction and the pinned OpenRouter audio/image route. Extraction completed; the provider returned HTTP200, but output failed the strict episode schema. No findings or ratings were published. The original implementation logged only `output_schema`, so the specific violating field cannot be established from that saved run. Added bounded field/error-code diagnostics for subsequent calls, excluding inputs, model text, unknown field names and credentials. This improves diagnosis; it does not claim the failure is repaired.

The profile conservatively reserves **$0.44** up front: $.32 for the full-context audio bound and $.12 for the visual recheck. The verified first-call price bound is $.3178544. The $2 shared lifetime limit remains unchanged. After the failed smoke: **$.96 allocated + $.92 held = $1.88 reserved; $.12 remains**. Actual cost of this failed response was not retained and is unknown. A reservation is not an invoice. No held amount was released and no retry was made. Neither the $.24 frame profile nor $.44 episode profile fits the remaining allowance.

`ENABLE_OPENROUTER_EPISODE=false` remains the fresh-clone and current local setting. The implementation is opt-in; enabling it is not proof of account validation. A later live check requires explicit additional allowance authorization as well as a configured provider. Receiving the Anthropic key does not reset or bypass the shared cap; its current adapter is frame/transcript-only and does not implement this episode audio contract.

## Validation and manual handoff

Offline checks cover source timestamps at multiple frame rates/nonzero PTS, real FFmpeg audio/no-audio extraction, cancellation, ownership, schema/evidence constraints, distinct temporal moments, price bounds, admission order and replay prevention. Browser checks use mocked assessment responses, clearly separate from live accuracy: six cards/dialogs, provenance/rubric, evidence seeks, legacy unrated state, profile selection without automatic calls, dark/light,320px and desktop/laptop fit. 262 offline checks and126 subtests passed before the final diagnostics change; the24 targeted adapter/episode tests, including the new diagnostics case, then passed. Nine real fixture/API checks passed; these prove application behavior only.

Manual UI check at `http://localhost:18730/studio`:

1. Open an existing review. Allowance is compact in the top bar; open it to see the full unchanged breakdown.
2. Confirm six cards above the player. Legacy reviews show **Not assessed**, not fabricated scores.
3. Click Character consistency and Story. Each explains the criterion and its core/additional role in Foxelli's brief, along with Fravli's separate rubric.
4. Check Findings, Transcript and Coverage, seek controls, keyboard dialog close/focus, dark mode and a narrow viewport.
5. Do not retry a paid review under the current remaining allowance. Existing results and free fixture previews remain available.

UI pass: details remain reachable without a large allowance banner or page-length findings panel; no overflow; truthful scores/limitations; evidence seeks correctly. M2 quality pass is still pending live schema repair/revalidation, original-note reconciliation, human-scored five-cut comparisons and explicit manual approval. All five supplied cuts are calibration data; no holdout claim is justified.

## 🔌 Connections needed

| Item | Why pending | Verification enabled |
|---|---|---|
| Live provider validation and explicitly revised allowance | First episode output failed; remaining $.12 cannot admit another call | Valid structured audio/sequence response and real six-card data |
| Human reference/output adjudication | Model judgments are not gold | Foxelli-aligned recall, false positives and timing |
| Offered Anthropic key, if supplied privately | Optional frame-provider comparison; no audio parity promised | Live Anthropic connection and controlled comparison within authorized budget |
| GCP endpoint after quality gate | Only hosting preflight exists | External upload/review/seek test |
