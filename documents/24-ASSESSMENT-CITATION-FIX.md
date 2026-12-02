# Why the scorecards showed “Not assessed”

December 3, 2026. A saved episode review showed all four core categories as unassessed and only Audio scored. Inspection of the private raw response identified two distinct problems: rejected assessment records and genuinely unsupported conclusions. This is not a successful Foxelli evaluation or a clean-video result.

## Exact diagnosis

The model returned six category records. Character consistency cited 10 evidence items, continuity and visual defects cited 18 each, and story cited 34. The assessment schema allowed only eight citations, so these four records were rejected before evidence validation. Lip sync explicitly abstained because the model reported no clear speaking mouth in its sampled temporal windows. Audio's 5/5 survived because it cited the direct audio source and met the output contract; it remains an uncalibrated model judgment.

Three suggested visual defects were omitted separately: one referenced nonexistent evidence; the other two failed the visual consistency/alternative-explanation checks. Their omission does not establish that the video is flawless. Nor would accepting their unsupported deductions produce a meaningful score.

## Correction and offline replay

Category assessments now allow up to 128 citations, preserving every reference for validation. No citation is silently truncated. Unknown or unsupplied IDs, insufficient comparison moments, missing direct audio/dense evidence, contradictory positive ratings and deductions without supported findings still withhold the score. More than 128 citations remains invalid. Policy version: `findings-aligned-ratings-v4`.

Replaying the preserved response offline through the corrected parser and unchanged evidence/score checks yields:

| Category | Structural replay result | Explanation |
|---|---|---|
| Character consistency | Provisional 5/5 retained | All cited evidence passes the structural checks |
| Continuity | Provisional 5/5 retained | All cited evidence passes the structural checks |
| Visual defects | Score withheld | Related findings lack retained support |
| Lip sync | Not assessed | Model explicitly abstained for the sampled speaking-mouth evidence |
| Audio | Provisional 5/5 retained | Direct source-audio citation meets the contract |
| Story | Score withheld | The 4/5 deduction has no retained same-category finding with shared evidence |

This replay is not a new inference, a listening review, human validation, or evidence that the provisional 5/5 scores are correct. It does not update the saved review or rewrite the original audit. New reviews use the corrected contract after the backend update; the historical review retains its recorded values.

## Validation and milestone status

The broad suite passed 410 tests plus 126 subtests; 11 opt-in tests were skipped. The nine real-stack API tests then passed separately in 13.66 seconds; the two opt-in PostgreSQL concurrency tests were not rerun. All five rebuilt backend images match the corrected source, and the running AI gateway reports the new policy and 128-item bound. New regression checks cover 10/18/34/128 citations, unknown evidence after the eighth reference, the 129-item bound, public score projection, and unchanged deduction/rejected-finding guards. Independent review found no code-level blocker. The private response and offline replay remain ignored under `output/evals/m2-score-diagnosis-20261203/`.

The cards rate an individual video on Fravli's provisional scale. Foxelli's evaluation grades the reviewer's ability to find actionable issues, avoid false positives, explain its approach, locate timestamps and control cost/speed. They are separate measures. Core categories that cannot produce supported assessments remain an M2 quality gap. This correction fixes avoidable data loss, not the broader editorial, temporal or perceptual shortcomings. M2 is not approved; GCP remains undeployed.

## 🔌 Connections needed

| Dependency | Current state | Enables |
|---|---|---|
| Provider | Already connected; no paid call made for this diagnosis | New bounded reviews using the corrected contract |
| Reliable temporal/editorial assessment and reference adjudication | Still incomplete | Meaningful coverage and verified Foxelli evaluation results |
