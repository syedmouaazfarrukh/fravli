# Foxelli development evaluation protocol

Design checkpoint, 2026-12-02. The supplied package contains five episodes with multiple cuts and version-specific strategist feedback. This document defines evaluation and a small M2 implementation slice. It reports no measured accuracy, performs no inference and does not authorize additional spending. Source material, original notes, filenames, series information and detailed reports remain private.

This supplements [the evaluation specification](06-EVALUATION.md) and [the existing evaluation CLI](../tools/evals/README.md). For this newly supplied package, the five-episode/version policy below replaces the earlier assumption of three development examples. All five supplied episodes are **development/calibration data**: feedback from all five has been inspected. No split or later freeze can restore an unseen evaluation claim. A genuinely new, untouched set would be needed to measure generalization.

## First baseline: one exact annotated cut per episode

Select the earliest version containing strategist notes for each episode. This is not necessarily version one, the latest version or the most polished cut. The private ingestion manifest records the selections and their hashes. Freeze those selections before running any baseline; do not change versions to improve a result.

The ingestion inventory selects these anonymous versions. These are source counts, not counts of confirmed defects:

| Episode ID | Selected version | Duration, approximately | Original top-level notes |
|---|---|---|---|
| `foxelli_01` | v1 | 155.086 s | 12 |
| `foxelli_02` | v2 | 156.061 s | 16 |
| `foxelli_03` | v1 | 165.349 s | 5 |
| `foxelli_04` | v2 | 87.284 s | 38 |
| `foxelli_05` | v1 | 209.962 s | 24 |

The initial selected-cut ledger therefore retains **95 top-level notes and one reply**. Later-version notes remain available privately for separate revision experiments; they are not added to this baseline's denominator.

1. Assign an anonymous episode ID and a distinct version ID. Preserve the source package unchanged and compute SHA-256 for every selected video and note file. Use the supplied file as the source of truth; an earlier master render is not available for comparison.
2. Read the numeric seconds in the structured notes, converting with decimal arithmetic to integer milliseconds. Retain the display timecode and original numeric value privately for audit. Display formatting can round differently and must not override numeric time.
3. Validate that each note belongs to its stated version, the video exists, and the timestamp lies within its probed duration. Quarantine contradictory or out-of-range records for adjudication rather than clamping them into the video or dropping them.
4. Record codec, dimensions, frame rate/time base, audio/video stream offsets and duration. Verify source-to-playback timing at an early, middle and late anchor. Version identity is `(episode_id, version_id, source_sha256)`, not a filename alone.
5. If normalization or excerpting is necessary, save the original, derivative hash and time mapping. Crops preserve the source time; clips carry source start/end. Distinguish transcoding artifacts from defects already present in the supplied cut.

The original application had a 180-second review cap; one selected cut contains four notes beyond that window. The December 2 compatibility change raises the default to 240 seconds and makes the evidence/manifest limits follow duration; real full-cut validation is recorded in the pilot report. **Do not silently truncate it and report full-episode recall.** Prefer testing and raising the explicit duration/resource/deadline limits for the supplied full cut. If an initial partial run is unavoidable, record the reviewed interval, retain out-of-window notes, and report full-scope coverage beside excerpt-only diagnostics. Unprocessed episodes and intervals remain visible failures/omissions. Extending media length also requires validating frame selection, decoder scratch space, queue deadlines and model input bounds; changing one environment value is insufficient evidence.

Later cuts are a separate revision-regression experiment. Never apply an earlier cut's timestamp directly to a later cut: edits can move or remove the event. A human must map the event and mark it `persists`, `fixed`, `removed`, `changed`, or `uncertain`. No notes on a later cut means **unannotated**, not clean or approved. Revised cuts from the same episode are correlated data, not independent test episodes.

## Preserve feedback before interpreting it

Store one immutable private record per supplied note, including source/version ID, original order, original timestamp, text, replies and source hash. A reply clarifies its parent by default; it is not automatically another reference issue. Do not assign severity when the strategist did not provide it.

Create a separate adjudication sidecar with these fields:

| Field | Contract |
|---|---|
| `note_id`, `version_id`, `source_sha256` | Exact private source linkage |
| `reference_state` | `confirmed`, `provisional`, `ambiguous`, `version_mismatch`, or `out_of_range` |
| `feedback_kind` | Observable defect, editorial preference/request, explanation/clarification request, or mixed |
| `review_area` | Character consistency, continuity, visual rendering, motion, lip-sync, audio, narrative/communication, or editorial coaching |
| `evidence_needed` | One or more of stills, paired moments, dense motion, synchronized audiovisual, dialogue/context, prior cut/episode, or external reference |
| `scope` | Current video, prior-version context, prior-episode context, or external creative intent |
| `parent_note_id`, `atom_ids` | Traceable split/merge decisions, never destructive replacement |
| `observable_start_ms`, `observable_end_ms` | Human-confirmed event location when known; otherwise null |
| `timestamp_precision_ms`, `rationale`, `adjudicator` | Explain localization and interpretation; preserve uncertainty |

Keep this sidecar separate from the current flat scoring JSONL. Export scoring views from it only after the classification policy is frozen. The existing scorer does not implement this provenance/coverage ledger.

Split a compound note only when it describes genuinely separable problems, with an explicit human rationale. Count atomic defects for matching, but also publish the original-note denominator and each parent's `none/partial/all` coverage. Otherwise splitting easy notes and leaving hard notes unsplit can inflate recall. Merge duplicate notes only in a derived defect view; retain the originals and the merge mapping. A stylistic instruction should not be converted into an invented physical defect just to fit the product's current categories.

## What can be judged from the video

| Feedback group | Appropriate evidence | Evaluation treatment |
|---|---|---|
| Visible character or object continuity | Relevant before/after moments, identifying visual details and scene context | Core objective-defect candidates; rule out deliberate time jumps, occlusion and different subjects |
| Rendering/text/anatomy defects | Original-resolution frame or crop; neighboring frames when ambiguous | Core candidates; tiny unreadable details or intended stylization require adjudication |
| Motion or lip-sync | Dense local sequence; lip-sync also needs synchronized audio | Core coverage requirement where applicable; sparse frames cannot validate it |
| Audio intelligibility, cuts or levels | Audio playback and appropriate measurements/context | Additional objective or mixed feedback; transcript alone cannot establish sound quality |
| Narrative communication or emotional continuity | Sequence, dialogue, reaction timing and potentially prior context | Evaluate separately; distinguish observable missing information from inferred desired intent |
| Pacing, performance, framing and dialogue rewrites | Editorial rubric and human judgment | Coaching/actionability assessment, not an objective-defect accuracy label by default |
| References to prior episodes, earlier cuts or creative intent | Material outside the current input | Context-required ledger; unavailable in the core single-video experiment |
| Terse or ambiguous feedback | Human interpretation of the cited cut | Remains unresolved until clarified; do not fabricate a specific defect |

Some notes span several rows. Annotate evidence needs explicitly rather than forcing each into the easiest group. In particular, changing mood can be an intentional performance choice; framing can be legible yet stylistically undesirable; a requested new action is not proof of a rendering failure.

For core inference, submit **the selected video only**, plus the generic frozen review profile. Do not send notes, replies, scripts, series bibles, cast images, previous-cut annotations or reference answers to context extraction, candidate generation or verification. Episode-local character references may be derived from that video. Prefer anonymous upload names so private titles and character names do not become hidden hints.

Series memory is a separately labeled future experiment, since the package permits exploring related episodes. It cannot be mixed into video-only scores. If tested, declare precisely which earlier videos or external references were supplied, and distinguish video-derived memory from privileged bible/cast/annotation inputs. Related episodes must remain grouped when designing any future split.

## Denominators and coverage

Maintain a reconciliation ledger from every supplied note in the selected cuts to its classified state. Report total original notes, atomic references, confirmed/provisional/ambiguous counts, context-required counts, unsupported-modality counts, out-of-window counts, version/timing problems and duplicate merges. Flags can overlap, so use per-note records and do not sum overlapping subtotals as though they partition the total.

Publish these views together:

- **Objective video-only reference recall:** matches divided by the frozen, adjudicated objective references observable from the supplied video. Include supported and unsupported modalities in this denominator. A model's lack of audio/motion support does not remove a reference it missed.
- **Supported-category recall:** a secondary diagnostic restricted to capabilities actually exercised. Always display its denominator beside the broader objective count; never present it alone as total task performance.
- **Original feedback coverage:** all original notes remain visible as fully addressed, partly addressed, unaddressed, context-required or unresolved. This measures feedback coverage, not objective accuracy. Subjective and unresolved notes are not quietly treated as either true defects or easy exclusions.
- **Run coverage:** scheduled/completed/failed/cancelled episodes, full and reviewed duration, notes inside/outside processed intervals and the actual evidence supplied per category.

If classification is still provisional, label the metric provisional and show both confirmed-only results and the number of unconfirmed references. Do not publish a single definitive recall percentage that depends on hidden exclusions. Empty objective views yield N/A, not 100%; the current CLI's confirmed-clean override must not be used merely because a note set contains only editorial requests.

Every failed episode remains in the scheduled-run table; its objective references count as missed for end-to-end recall. Report successful-processing recall separately if useful. Frame extraction is not model coverage: record selected image count/IDs and time distribution actually sent, plus any omitted modalities. All model outputs remain partial when material categories are unsupported.

## Matching, timing and false positives

Human adjudication establishes whether a prediction and reference describe the same concrete problem at the same event. Category agreement and nearby timestamps are insufficient. Match one prediction to at most one atomic reference and vice versa, using deterministic maximum matching. Preserve the pair rationale and report category disagreements separately. A broad generic note cannot claim several defects.

Use the existing default **±1,000 ms** point tolerance, expanded only by a pre-recorded annotation uncertainty. This is our evaluation convention, not a claimed Foxelli rule. Preserve the strategist's original timestamp; a decimal timestamp expresses numeric precision, not guaranteed defect-onset accuracy. If a click marks a reaction or the end of a scene, a human may add an observable interval with rationale before matching. Keep original-time and adjudicated-event timing results separate. Do not enlarge a window after seeing a prediction simply to produce a hit.

For point references, compare the prediction onset, not merely whether its broad interval contains the point. For interval references, require overlap and explicit event-localization confirmation; report onset distance to the interval and prediction duration so episode-long predictions cannot pass unnoticed. For continuity breaks, localize the later moment exposing the discrepancy and retain the earlier comparison evidence. Untimed or unlocalizable references can have semantic matches but no invented timed hit. Report raw timing errors, median/max error and within-tolerance counts; small samples do not justify elaborate percentile claims.

Strategist notes are incomplete annotations. Each prediction therefore needs one of these dispositions after reviewing the source evidence:

1. Same issue as a reference, with timing recorded separately.
2. Additional actionable issue absent from the notes.
3. Incorrect or non-actionable claim.
4. Duplicate of another prediction about the same issue.
5. Unresolved pending review.

Unlisted predictions are unresolved by default, not false. Reviewers should be blinded to model/profile where practical. An assistant can propose a disposition, but it stays provisional until human confirmation. Report original-reference matches separately from additions; accepting a new finding must not rewrite the frozen baseline reference set.

For a consistent semantic matching, let `S` be matched predictions, `T` its adequately timed subset, and `A/F/D/U` be additional/incorrect/duplicate/unresolved predictions. Then `P = S + A + F + D + U`; semantic recall is `S/G`, timed recall is `T/G`, actionable precision is `(S+A)/(P-U)`, and the incorrect-plus-duplicate share is `(F+D)/(P-U)`. Report adjudication coverage `(P-U)/P` and null zero denominators. A genuine but mistimed reference match is not a new issue or automatically false.

**Small scorer gap to close:** the existing CLI uses timed matches in its main `M/A/F/D/U` partition and computes semantic matches separately. It has no explicit mistimed-reference classification, so it must not be presented as implementing the semantic partition above. Preserve its existing output, add the semantic-disposition view and timing subset with tests, and version the scoring policy. Use deterministic matching that maximizes semantic matches, then timed matches among those solutions, with stable IDs for ties; report this rule rather than choosing a favorable assignment by hand. Until implemented, disclose the existing CLI's counts and keep semantic/actionability adjudication in a separate auditable report.

## Cost and reproducibility

Freeze video/note/classification hashes, code and image revisions, model tag/digest, prompt/schema versions, extraction/sampling rules, input caps, output/thinking limits and scoring policy. Save failures, cancellations, retries and invalid responses, not only successful outputs. Retain evidence until adjudication finishes under the established private-retention policy; the CLI's default media cleanup can otherwise remove the evidence needed to judge findings.

The later accepted **$2 shared lifetime demo ceiling** supersedes the original $3 aggregate experiment ceiling and includes any paid baseline, verification, retry and tuning calls; it is not a new allowance per episode or per revision. Record spend already incurred before admitting another request. Local inference has zero provider API charge, but consumes compute and electricity; do not call it zero total operating cost. Separate paid inference usage/cost from VM/storage/network costs and local resource measurements. Unknown provider cost stays unknown with its conservative reservation held. No cost or speed claim is inferred from a failed model call.

Record queue wait, decoding, inference and total wall time separately where available. A timeout is a recorded failed attempt, not a reason to run unbounded retries. Compare methods with the same model, selected cuts and cost/input ceiling; provider swaps are separate experiments. All results on this package remain calibration results, even if a prompt is frozen before a particular run.

## Small M2 implementation plan

This sequence develops reviewer quality, not provider-account, BYOK or hosting features. Keep the existing ten-container architecture and production API path.

| Step | Small concrete change | Acceptance evidence |
|---|---|---|
| 1. Version-safe corpus | Private selected-cut manifest, immutable notes, classification sidecar and denominator reconciliation; full-duration preflight | Five selections hash-verified; every selected note retained; mismatch/out-of-range/untimed cases visible; label fields refused by inference manifest |
| 2. Reliable B0 baseline | One validated local image-capable model, existing sampled-frame path, bounded outputs and durable failures | Owned-sample success first; all selected full cuts attempted once within limits; valid evidence/schema or explicit failure; no paid fallback |
| 3. B1 paired comparisons | Add shot boundaries and a bounded set of adjacent-shot before/after pairs plus episode-local recurring visual references | Every pair carries two source timestamps; candidate evidence exists; deliberate cut/occlusion controls do not become automatic errors |
| 4. B2 targeted verification | Recheck only proposed visual candidates using original-resolution crops and a short surrounding sequence; allow rejection | Preserve candidates and decisions privately; report accepted/rejected true/false findings and any recall lost; no unsupported lip-sync claim |
| 5. Scoring and handoff | Human pair/actionability review, semantic/timing partitions, category coverage and aggregate report | One-to-one matching, duplicate/mistimed/unknown tests, per-episode raw counts, full cost/failure ledger and manual seek validation |

Keep B0 predictions immutable. For the first comparison, change one component at a time: B0 → paired evidence → targeted verification. Record prompt changes and rationale from development errors; do not embed episode-specific answers or rules. Defer native audiovisual scoring and editorial coaching until a tested evidence path exists; retain their reference counts and unsupported status in the report. Do not add a universal quality score.

Engineering tests should include wrong-version rejection; timestamp conversion at minute boundaries; offset/seek checks; a note outside the processed interval; a failed episode retaining its denominator; a mixed/compound note with preserved parent; an additional genuine finding; a duplicate; an ambiguous stylistic note; a semantic match outside timing tolerance; and a zero-reference objective view that is not declared clean. A clean engineering run does not establish accuracy.

Deliver a concise aggregate report with anonymous episode/version IDs, method and capability coverage, reference counts and disposition counts, semantic/timed recall, adjudicated actionable precision, timing errors, failures, latency and cost. Include known limitations and the next measured change. Public documentation contains no source names, screenshots, note quotations, source paths or private download links. Milestone completion still requires the existing manual acceptance process; this protocol does not close M1 or M2.

## 🔌 Connections needed

| Input | Purpose | Verification enabled |
|---|---|---|
| Human review of classifications and matches | Strategist comments mix defects, intent and editorial preference | Confirmed reference scope and actionable precision |
| Reliable local model and tested full-duration path | Prior attempted inference is not validation | First reproducible baseline on the selected cuts |
| Fresh untouched evaluation material later | All five supplied episodes are calibration data | Generalization assessment |
| Explicit modality implementation where needed | Stills do not establish sound or motion quality | Audiovisual/category coverage rather than inferred support |
