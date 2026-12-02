# M2 validation checkpoint and remaining approval gates

**Superseded checkpoint:** the authorized campaign has now run. See [final comparison and postbenchmark build](22-M2-LIVE-RESULTS.md) for current results, allowance and approval blockers. The details below preserve the pre-campaign checkpoint.

Status, December 2, 2026: further engineering fixes and offline evaluation preparation are complete for this checkpoint. **M2 is not complete or ready for milestone approval.** The experimental episode profile still needs a successful live run and a measured five-cut comparison. Mo subsequently authorized $6 lifetime total for M2 testing. One owned validation must pass before the five-cut comparison; no automatic retry after a failed validation.

## Engineering changes

- A malformed individual rating or private character/prop observation no longer discards otherwise valid independent findings. Six category slots always remain visible; invalid, missing or duplicated assessments become **Not assessed**, never a guessed score. A malformed finding also withholds its affected category rating. Unknown envelopes, duplicate JSON object keys, non-JSON numbers, excessive arrays, wholly unusable records, truncated output and unapproved provider routes still fail.
- The application's own abstention object now satisfies its schema. The prompt includes a valid abstention example and tells the model to omit unsupported tracks. The old live failure's exact field remains unknown, so this is a reproduced failure-mode correction, not proof of that call's root cause.
- Private character/continuity observations must reference transmitted frames at distinct source moments. Duplicate finding identities are withheld; exact duplicate findings remain deduplicated. Character/continuity timestamps must identify the later revealing frame, not merely the earlier reference image.
- Audio evidence carries the actual aligned decoded duration. The gateway checks WAV format, declared duration and complete PCM payload. Audio/lip-sync findings cannot cite unheard audio or satisfy a dense-window requirement with images after audio ends. An applicability judgment without affirmative evidence becomes Not assessed.
- Valid provider cost/token metadata is captured before content/completion validation. Failed outputs can be retained as bounded **operator-only** call diagnostics under the current stage fence, without settling, refunding, retrying or publishing the failed output. Logs and public error messages exclude model text. Existing metadata retention applies; automatic metadata purge is not implemented.
- Docker separates stable FFmpeg installation from application source so future source-only media-worker builds can reuse the decoder layer. No local vision model is loaded and no other project's containers were changed.

The inference prompt version is `episode-audio-dense-rubric-v2`. The rating rubric remains provisional `fravli-editorial-1-to-5-v1`. Source grounding checks and a second model pass do not establish perceptual correctness.

## Evaluation package

The ignored private package under `output/evals/m2-completion-20261202/` contains:

| Artifact | Purpose |
|---|---|
| `ORIGINAL-NOTE-CHECKLIST.private.md` | All 95 original notes plus 1 reply, exact source pointers, proposed interpretation and human review fields |
| `note-adjudication.private.json` | Version/hash-linked ledger; all human decisions remain unresolved |
| `provisional-candidate-review.private.json` | Nine saved claims, assistant-only diagnoses; seven checked against source frames, two still requiring playback |
| `candidate-review.private.json` | Preserved candidate/published outputs for comparison |
| `aggregate.json` and `REPORT.md` | Anonymous mechanical counts, failures/coverage and unknown metrics |
| `inference-manifest.private.json` | Five hash-verified input files, no strategist labels |
| `live-campaign-plan.private.json` | Bounded proposed calls and stop conditions; execution authorized after the owned validation gate |

Text triage of all 95 notes proposes 38 editorial, 21 mixed, 17 temporal, 8 context-required, 6 observable-visual and 5 audio items. These are routing hypotheses, not confirmed defects or a rewritten gold denominator. Notes, interpretations, source-frame extracts and predictions remain private and never enter inference.

Historical evidence covers **2/5 cuts live-reviewed**, four live attempts with 3/1/0/0 published findings. Two saved visual-check passes changed 2→0 and 3→0 candidates. The other three cuts have fixture processing only. Filtering counts do not prove false-positive removal. The provisional frame review found different people, reversed comparison order, already-visible details and incomparable camera views; several verifier explanations were also unsupported. These observations motivate fixes but do not constitute human-adjudicated recall or precision.

`python -m tools.evals.report` now reconciles the complete original-note ledger with attempts. It rejects hash/version/count mismatches, keeps fixture/replay separate, retains failed or unattempted episodes, requires explicit human confirmation for confirmed note coverage and exports only allowlisted aggregate fields. Atomic semantic/timing scoring remains a separate command requiring explicit adjudication. See [evaluation tooling](../tools/evals/README.md).

## Spending and live plan

The held failed owned-call reservation remains $.44. A read-only [generation metadata lookup](https://openrouter.ai/docs/api/api-reference/generations/get-request-&-usage-metadata-for-a-generation) recovered provider-reported actual cost **$.0027173**, 48 image inputs and 1 audio input. Stored completion recovery returned 404; no response body was recovered and no generation was rerun. Actual cost is recorded privately alongside the original failure. It does not release the reservation or imply the full lifetime invoice is reconciled.

Before this campaign, reservations were **$.96 allocated + $.92 held = $1.88**. Mo explicitly authorized **$6 lifetime total for M2 testing**; local lifetime and daily guards are set to $6 without releasing historical reservations. This is spending authorization, not milestone acceptance.

| Proposed step | Reviews × reservation | Maximum |
|---|---:|---:|
| Owned episode-profile validation | 1 × $.44 | $.44 |
| Five-cut frame baseline | 5 × $.24 | $1.20 |
| Five-cut episode candidate | 5 × $.44 | $2.20 |
| Existing reservations | — | $1.88 |
| Maximum lifetime reserved after this plan | — | **$5.72** |

The authorization covers this bounded plan. If the owned validation fails, stop before corpus runs; preserve diagnostic evidence and do not retry automatically. Neither historical reservations nor other projects' provider-key settings are changed. This is a bundled pipeline comparison, not an isolated feature ablation or a holdout estimate. All five examples are calibration data because their notes have been inspected.

## Reproducible checks and manual acceptance

Validation at this checkpoint: **317 tests and 126 subtests passed**, with 11 opt-in tests skipped in the broad run. The nine real-stack API tests then passed separately against the rebuilt services; the two database concurrency tests were not rerun in this checkpoint. The scorecard browser suite passed with mocked model responses. The offline suite, real FFmpeg tests, real fixture/API checks and mocked scorecard browser tests verify engineering behavior. They do not measure video-review accuracy. Relevant commands from the repository root, using an environment with the pinned service dependencies, pytest, FFmpeg and Playwright installed:

```bash
PYTHONPATH=services python -m pytest tests services/tests -q
FRAVLI_TEST_VIDEO=apps/studio/public/demo.mp4 python -m pytest tests/test_api_integration.py -q
python tests/browser_scorecards.py
```

Manual UI checks remain in [the episode assessment handoff](20-EPISODE-ASSESSMENT.md): existing reviews have six unrated cards with criterion explanations; no retroactive or fixture scores; compact allowance details, reachable Findings/Transcript/Coverage and source seeks. These checks are available now, but they are not the complete M2 approval test.

Before asking Mo to approve **M2 as complete**, provide:

1. Successful owned live episode-profile result with valid source evidence, honest abstentions and no fabricated identities/scores.
2. Frozen baseline/candidate outputs for all five exact cuts, including failures, processing time, reported cost and reservations.
3. Original-note coverage plus reviewed semantic/actionability/timing dispositions, clearly distinguishing assistant proposals from human confirmation. Report raw counts and unknowns; no invented official overall grade.
4. A measured comparison with false positives, misses and verification losses exposed. No claim that all six categories are fully validated or that 8fps sampled windows prove lip sync.
5. A working local review/seek demonstration and a concrete final approval checklist. Mo's explicit approval then closes/tags M2; GCP is M3.

## 🔌 Connections needed

| Dependency | Current blocker | Enables |
|---|---|---|
| Testing allowance | $6 lifetime explicitly authorized; owned validation still required | Live schema validation and five-cut comparison |
| Confirmation of provisional interpretations/dispositions | An assistant is not a human strategist | Human-confirmed coverage, actionability and timing metrics |
| Optional offered Anthropic key | Not supplied; existing adapter is frame/transcript-only | Separate provider comparison within an authorized allowance |
