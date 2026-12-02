# M2 live comparison and remaining quality blockers

> Historical frozen campaign. See the [later bounded provider comparison and current allowance](23-M2-PROVIDER-COMPARISON.md); the measurements below are preserved.

December 2, 2026. **The bounded evaluation is complete; M2 is not ready for approval.** The current model failed to demonstrate useful coverage of the supplied strategist feedback. Software tests passing and successful HTTP responses do not establish review accuracy. M1 remains at manual acceptance; M3/GCP is not deployed. No milestone is closed or tagged by this report.

## What ran

Mo explicitly authorized **$6 lifetime total** for M2 testing. The existing $1.88 of reservations was preserved. An owned 15-second dialogue clip passed the episode integration gate: valid response, honest abstentions and no published issue, in 12.374 seconds, with $0.0022738 provider-reported cost and a $0.44 reservation. This proved the media/schema path, not rating accuracy.

We then froze inference at commit `d36e32eaa36337fc43bcea7465dd51fbca9d639c` and ran each of five exact, hash-verified full cuts through `openrouter-frames` and `openrouter-episode`, sequentially. The model was `google/gemini-2.5-flash-lite` through OpenRouter. The episode prompt was `episode-audio-dense-rubric-v2`; baseline was `visual-dialogue-shot-v3`. Source notes were never included in inference. There were no automatic retries. All five examples are calibration data, not a held-out test.

| Observation | Frame baseline | Episode candidate |
|---|---:|---:|
| Attempts | 5 | 5 |
| Partial results / failed jobs | 5 / 0 | 4 / 1 |
| Published model findings | 1 | 2 |
| Published local signal warnings | 11 | 0 |
| Model findings judged false/nonactionable by assistant source review | 1 | 2 |
| Other published warnings still unresolved | 11 | 0 |
| Defensible original-note matches identified in assistant review | 0 | 0 |
| Sum of upload/preparation/poll wall time | 589.647 seconds | 801.119 seconds |
| Known provider-charge lower bound | $0.0123654 | $0.0202175 |
| Runs with unknown full charge | 1 | 1 |

The baseline's last visual verifier was unavailable; its initial charge is known but the full charge is not. The candidate's second job failed at the provider request. The frozen diagnostics did not retain the exact upstream response, so the cause is unknown. A failed cut remains in the denominator, not silently excluded or treated as a zero-cost success.

The baseline appends local near-silence warnings; the candidate does not. This comparison therefore changes several parts of the pipeline at once. Fewer surfaced warnings do not demonstrate improved perception. First-pass snapshots also differ: baseline saved evidence-valid candidates, whereas episode audits saved normalized records before evidence binding. Three invalid baseline records and three malformed candidate records cannot be reconstructed from their frozen audits. No isolated ablation or causal improvement claim is made.

## Why the quality gate failed

- **False visual comparisons survived verification.** The retained baseline state-change claim is contradicted by both source frames. The verifier's own observations described an unchanged state, yet it accepted the claim.
- **Story events were mistaken for defects.** The candidate retained two ordinary narrative events as visual defects, including one critical finding. The descriptions did not establish a technical rendering defect.
- **Evidence descriptions were hallucinated.** Another candidate and its verifier described an object absent from both cited images. The exact prepared JPEG hashes and original source frames were checked: the images match their timestamps. This instance is a model grounding failure, not an extraction-offset defect.
- **Audiovisual evidence requirements were not followed.** Claims omitted direct audio evidence, cited ordinary stills as mouth-motion sequences, or placed claims outside the supplied dense windows. They were withheld; withholding does not prove the underlying claim false.
- **Ratings were unreliable or absent.** Only 4 of 30 candidate category slots had scores, all provisional 5/5; the other 26 abstained, including the failed review's slots. Seven category records were invalid/missing. None of the four completed candidate reviews returned a valid Story assessment. Some explanations incorrectly limited the whole review to short windows despite broad context frames, or required a visible recurring speaker for simple audio checks.

All **95 original notes plus one attached reply** remain private and intact. There are 380 note/method/stage rows (95 × 2 profiles × 2 stages), including editorial and context-dependent feedback. No defensible match was identified in the retained outputs by this assistant review. This is not human-confirmed zero recall: semantic matches, additional findings, actionability and exact onset timing still require human adjudication. Source timestamps can be editorial anchors rather than defect onsets.

Foxelli's official weights remain **40% issues found, 25% false positives, 15% approach, 10% timecodes, 10% cost/speed**. No normalization or pass threshold was supplied, so we do not invent an overall grade. The clickable product cards use Fravli's provisional 1–5 editorial scale, not those reviewer-evaluation weights. Lip sync is part of the core visual requirement; audio/story are additional categories. Neither frame sampling nor three short 8fps windows establishes complete temporal coverage.

## Fixes built after the frozen comparison

These changes are implemented and software-tested. They were **not** used to generate the comparison above and do not retroactively change its findings or scores:

1. A visual verifier must describe a structurally consistent state transition. Disappearance requires clearly visible comparable regions with present → absent; appearance requires absent → present; attribute changes need distinct normalized attributes. A comparison cannot bypass this as a single-frame defect. A model can still hallucinate those states; this is a consistency guard, not a trusted detector.
2. A score below 5 requires a retained same-category finding with shared evidence. A 5 conflicts with any retained issue in that category and is withheld. The guard never invents or improves scores. Policy: `findings-aligned-ratings-v2`.
3. Frame manifests identify context, detail and temporal images. Prompts confine the short-window restriction to motion/lip sync, explain direct-audio and dense-window evidence requirements, separate technical defects from story events, and allow audio level/cutoff review without a visible speaker. New versions: `episode-audio-dense-rubric-v3`, `visual-dialogue-shot-v4`, verifier `visual-state-transition-v2`.
4. Bounded raw outputs and provider error bodies are retained only in private operator audits, including verification failure diagnostics. Public cached replay returns only findings and usage. A 403 now reports a blocked request rather than necessarily an invalid API key; the historical failures' causes remain unknown.
5. The Coverage panel distinguishes context/detail/dense supplied images from available regular frames, preventing misleading text such as “48 of 30.” The six clickable cards, compact allowance and tabbed findings inspector remain intact.

## Validation and local inspection

The postbenchmark broad suite passed **342 tests and 126 subtests**; 11 opt-in tests were skipped (nine API tests and two PostgreSQL concurrency tests). The nine real-stack API tests then passed separately in 9.68 seconds. Backend/studio production builds, the updated mocked scorecard browser suite, and read-only browser inspection of an actual saved candidate review passed. Source playback/seek, the criterion dialog and coverage breakdown were checked; all 11 local services are healthy. The private HTML report also passed browser checks for all five local videos, both profile tabs, keyboard navigation, evidence seeking, visible failed runs and 375px layout, with no external network requests. The two PostgreSQL concurrency checks were not rerun in this checkpoint. Software checks exercise bounds, strict schemas, isolation, replay, budget and UI behavior; they do not prove perception quality.

From the repository root with the documented pinned dependencies and Playwright installed:

```bash
PYTHONPATH=services python -m pytest tests services/tests -q
FRAVLI_TEST_VIDEO=apps/studio/public/demo.mp4 python -m pytest tests/test_api_integration.py -q
python tests/browser_scorecards.py
```

The private comparison package is `output/evals/m2-completion-20261202/live-comparison/`. `REVIEW.html` is a local, network-free report with source playback, baseline/candidate outputs, scores and evidence seeks; it requires the original local media paths. `REPORT.private.md`, `judgments.private.json` and `note-coverage.private.jsonl` preserve the detailed audit. Do not publish these artifacts or the private runner session cookie. Existing user browser sessions cannot access runner-owned reviews; do not make those reviews public to work around isolation.

Inspection does not require another paid review. Open the private HTML, compare both profiles, check a cited source moment, and review the score rationale/coverage. For the running application use `http://localhost:18730/studio/new`; **Try sample** exercises the free, clearly simulated fixture flow. Historical reviews retain their original recorded assessments and are not silently rescored by new code.

## Budget and next milestone gate

The ledger is **$4.12 allocated + $1.60 held = $5.72**, leaving **$0.28** under the authorized $6 lifetime cap. Reservations deliberately remain conservative, including failed calls. This is Fravli's allowance, not the shared provider account balance or an exact invoice. The known campaign charges are much smaller, but unknown charges and reservations have not been erased. The remaining $0.28 cannot admit another $0.44 episode review. No further paid call was made after the campaign.

The next experiment should test an alternative frame reviewer using Foxelli's offered Anthropic key on a small, frozen subset before another corpus run. Its existing adapter is frame/transcript-only; it does not provide direct-audio parity. First verify the chosen model/pricing and conservative reservation, then establish evidence grounding and actionability before expanding. A key does not bypass the $6 cap. Any additional allowance must be explicitly authorized; no speculative retries or automatic model fallbacks.

M2 can be handed over as complete only after a measured improvement addresses the quality blockers, the original-note/false-positive/timing dispositions are reviewable, and Mo performs the manual approval step. GCP release remains M3. We are handing over the failed evaluation honestly, not asking Mo to approve a passed milestone.

## 🔌 Connections needed

| Dependency | Current state | Enables |
|---|---|---|
| Foxelli's offered Anthropic key | Not supplied; frame/transcript adapter implemented | Controlled alternative-provider comparison after model/cost preflight |
| Additional live-test headroom if required | $0.28 remains; no reset or automatic increase | A separately bounded validation beyond remaining allowance |
| Human review of source-note and finding dispositions | All judgments explicitly assistant-only | Confirmed semantic/actionability/timing metrics and eventual M2 acceptance |
| GCP release | Not deployed; follows M2 quality gate | Hosted access and deployment verification |
