# Visual quality correction

December 2, 2026. A user review exposed a false accessory-disappearance claim: both cited frames show the accessory. The original prediction and source evidence are frozen privately. This is a confirmed failure of visual interpretation, despite valid evidence IDs and timestamps. Engineering tests passing did not establish reviewer accuracy.

## Implemented change

The media worker keeps the existing source-aligned 500 ms frames and adds a sequential, low-resolution FFmpeg scene-change pass (threshold 0.25). Its cues are heuristic, not semantic shot labels. A bounded selector balances uniform coverage with before/after cut pairs, maintaining chronological evidence. A failed scene pass falls back to uniform selection. It cannot recover details between extracted frames.

OpenRouter now accepts at most 48 selected images; Anthropic retains its 24-image bound. The input byte bound remains 10 MiB. The conservative OpenRouter full-context price bound changes from $0.1056792 to $0.1056816 per generation, below the unchanged $0.12 reservation. The endpoint and model are unchanged. More images and a different selector are experimental changes, not a measured recall gain.

With `ENABLE_VISUAL_VERIFICATION=true`, OpenRouter and Anthropic run a separate visual check after candidate generation. At most four visual claims are selected, with all cited frames and bounded neighboring context, within 24 verification images. The second pass records independent observations of the earlier/later images, then checks subject identity, visibility and alternative explanations. “Supported” comparison claims require the same subject and visible detail at both moments, with ordinary explanations ruled out. These checks also apply to multi-image visual-defect claims. Rejected, uncertain, over-capacity and failed-check claims are withheld.

This is a **second call to the same model**, not an independent evaluator, a human check, or a correctness guarantee. Both calls can make the same error. Accepted findings remain `baseline_unverified`, and the studio displays counts and that limitation. Original-resolution crops, native video/motion review and lip sync are not implemented by this change. Story remains a single-pass automatic-transcript check; local audio remains signal observations.

The reported missing-audio-tail warning was also traced to a sub-millisecond duration rounding difference. Audio checks now tolerate at most one millisecond of PCM/video rounding; genuine longer unchecked tails still produce the warning. No audio is fabricated or padded by this fix.

## Accounting and failure behavior

The shared lifetime allowance remains **$2**, including all historical reservations. No refund, reset or increase was made. Each provider generation retains a $0.12 bound; verified reviews reserve **$0.24 before either generation**, and the per-review default is now $0.24. The whole reservation remains allocated even when no visual candidate needs a second call. The studio advertises the full admission requirement before submission.

The existing logical call identity is unchanged, so an interrupted/replayed old review cannot become permission for additional calls. Cancellation/lease checks run before verification evidence transfer and again before generation. No retry or model fallback is added. Successful calls preserve candidates and model verdicts in the internal ledger cache. If verification fails, visual suggestions are withheld, useful story/audio output can remain partial, and the complete reservation stays held. A fenced internal `record-held` operation saves diagnostics without changing status or enabling replay. Public projections exclude the private audit payload.

Usage records distinguish generation and verification tokens/costs and their aggregate. An unknown failed second-call cost makes total reported cost unknown; the first known cost remains available separately. No provider invoice is inferred from reserved allowance.

## Local operation and handoff

New `.env.example` configurations enable visual checking but keep live inference disabled. Existing installations must set `ENABLE_VISUAL_VERIFICATION=true` and `REVIEW_BUDGET_USD=0.24` while preserving `DEMO_BUDGET_USD=2`, keys and ledger. Rebuild and recreate the affected services sequentially:

```bash
COMPOSE_PARALLEL_LIMIT=1 docker compose -p fravli build api orchestrator ai-gateway media-worker review-worker studio
COMPOSE_PARALLEL_LIMIT=1 docker compose -p fravli up -d --no-deps --wait api orchestrator ai-gateway media-worker review-worker studio
```

Open the studio and create a **new review**. Historical reviews remain unchanged, including known wrong findings; preserving the baseline makes comparisons auditable. Check that the selected profile shows a $0.24 reservation, playback and evidence seeking work, and the result explains sampled-frame and verification counts. A zero-finding result means no retained suggestions under this coverage, never proof of a defect-free episode.

Pass: safe admission, actual source evidence, no unqualified “verified” badge, withheld claims visible in counts, partial/unsupported categories honest, and no broken seeking. Fail: wrong subject comparison, an absent-item claim contradicted by its frames, hidden verification failures, invented audio/motion support, or any allowance reset. Formal quality acceptance still needs human adjudication and Mo's milestone approval.

## Evaluation scope

The affected supplied cut has 38 original strategist notes. Provisional evidence-needs classification is five appearance/presentation, seven temporal/editing, one audio-delivery, and 25 narrative/editorial/context notes; some are subjective and three especially ambiguous. These are **source-note counts, not confirmed defects or a recall denominator**. Raw notes and classification records remain private and never enter inference.

Preserve first-pass candidates, verifier decisions, final findings, exact source versions, code/configuration, costs and failures. Measure whether verification rejects false claims and whether it also removes genuine ones. Evaluate sampling changes separately where budget permits; a combined change cannot isolate which component caused a result. No score or generalization claim follows from one calibration episode. The broader pacing/coaching, dense-motion, crop and audiovisual work remains in M2's backlog.

## Validation record

The affected exact source cut completed the updated production path in **73.497 seconds**, with 48 of 175 frames selected and 43 scene cues. The first pass produced two candidates describing apparent plot events as visual defects. The second model pass labelled both supported but set `same_entity=false`; the deterministic comparison guard withheld both. Final result: **zero retained findings**. The original accessory claim did not recur, but it was not directly submitted as a frozen candidate to this verifier, so this run does not prove that the verifier rejects that exact claim.

This is evidence that the guards can withhold internally inconsistent model verdicts, and evidence of the model's continuing confusion between narrative events and production errors. It is not a successful recall result. Sampling and prompting changed together, so no isolated causal improvement is claimed. All inference received only footage/transcript, never strategist notes.

Both provider calls completed; reported combined cost was **$0.0025686**, with 21,910 input and 944 output tokens. The full **$0.24** remained allocated. After the user's preceding review and this experiment, the shared ledger is **$0.72 allocated + $0.48 held, leaving $0.80**. Nothing was refunded or reset. Raw candidates, verdicts, media hashes, source evidence, sampler metadata and implementation hashes are preserved privately. No additional paid retry was made.

Automated counts are recorded in PROGRESS.md. Synthetic and mocked tests prove execution and failure contracts, not image interpretation. A new stronger-model comparison and measured temporal/detail work remain necessary before submission-quality claims.

## 🔌 Connections needed

| Item | Purpose | Live evidence enabled |
|---|---|---|
| Human adjudication | Separate objective defects from editorial preference | Defensible precision, recall and usefulness |
| Foxelli Anthropic key | Direct provider is implemented but not live-tested | Account/schema compatibility and provider comparison |
| Dense motion, detail crops and audiovisual methods | Current still-image coverage remains limited | Broader category coverage, including lip sync |
| GCP release | Local only | External reviewer access after acceptance |
