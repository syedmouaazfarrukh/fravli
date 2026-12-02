# M1 verification

These checks verify fixture-mode engineering behavior. They do not measure model quality, Foxelli recall, or live inference cost.

## Automated checks

Provider connection checks: `PYTHONPATH=services python -m unittest discover -s tests -p 'test_provider_setup.py' -v` in an environment with the service dependencies. These use synthetic credentials and mocked HTTP; they cover private key-file replacement/preservation, rejected metacharacters/symlinks, metadata-only requests, no redirects and redacted error paths. Actual account access and one paid review follow the separate [live review guide](../documents/11-FIRST-LIVE-REVIEW.md).

From the repository root, using a Python environment with `httpx` installed:

```bash
python -m unittest discover -s tests -p 'test_scoring.py' -v
FRAVLI_TEST_VIDEO="$PWD/apps/studio/public/demo.mp4" \
FRAVLI_BASE_URL=http://localhost:18730 \
python -m unittest discover -s tests -p 'test_api_integration.py' -v
```

The real-stack suite explicitly skips without `FRAVLI_TEST_VIDEO`; a skipped suite is **not a passing integration run**. Use an owned, tiny synthetic MP4. API tests create independent cookie sessions and delete their uploaded assets on completion. Never target an unrelated deployment or customer data. All review requests select the nonbillable `fixture` profile.

| Area | Automated expectation |
|---|---|
| End-to-end fixture review | Real upload/extraction; terminal partial; simulated finding; actual image evidence; no claim of live AI |
| Ownership | Other sessions cannot read/play/cancel/delete the asset, review or evidence |
| CSRF | Missing or foreign token and foreign Origin are rejected |
| Idempotency | Repeated key + payload returns one review; changed payload conflicts |
| Playback | Prepared proxy served; bounded/open/suffix Range responses match its bytes; unsatisfiable request returns 416 |
| Validation | Invalid magic rejected; unavailable profile cannot start a provider call |
| Delete/cancel | Access revoked; cancellation prevents publication |
| Offline evaluation | Human semantic eligibility, one-to-one matching, duplicate control, N/A denominators and visible timing misses |

Local-origin regression: run the browser smoke separately with `FRAVLI_BASE_URL=http://localhost:18730` and `FRAVLI_BASE_URL=http://127.0.0.1:18730`. Run these sequentially because the application intentionally has one upload slot. Both must upload successfully; foreign origins, other ports and invalid CSRF tokens must still fail. `test_browser_origins.py` also checks that hosted deployments receive no automatic loopback aliases.

## Local vision adapter regression

`tests/test_ai_boundary.py` now also checks the explicit local-model context/output settings, schema grounding, exhausted-output rejection, stable logical call identity and rejection of real-but-unsampled evidence without settlement or automatic retry. These mocked checks do not establish model quality. Actual pilot attempts and failures are recorded in [the local pilot](../documents/14-LOCAL-EVALUATION-PILOT.md).

## OpenRouter allowance regression

Run `PYTHONPATH=services python -m pytest services/tests tests --ignore=tests/test_api_integration.py -q` with the locked service dependencies. `test_openrouter.py` mocks all provider requests: price drift, routing, output limits, simplified wire schema/full local validation, response aliases, safe errors and reservation ordering. `test_demo_budget.py` and `test_public_errors.py` cover Decimal admission, expiry, idempotent replay and error redaction. These tests spend nothing.

`services/tests/test_budget_postgres.py` is opt-in and refuses normal application databases. Create a fresh disposable database named `fravli_budget_test_<suffix>`, set only its DSN in `FRAVLI_TEST_DATABASE_URL`, and run that file. It creates its own schema, races real reservations through the actual admission code and verifies a fresh-process read after settlement/day rollover. It removes its schema; the operator removes the disposable database. Do not point it at production or print credentials.

`python tests/browser_allowance.py` uses the localhost gateway with intercepted allowance/profile/error responses. It covers disabled paid actions, free fixture access, before-upload rechecks, cancelling during the allowance request, structured error rendering and 320px layout. It never invokes a provider. The separately authorized owned live test and remaining limitations are in [the allowance runbook](../documents/16-DEMO-ALLOWANCE.md).

`python tests/browser_inference_handoff.py` intercepts every API response and never calls a provider. It checks the connected-AI default without automatic execution, free sample selection, conversion of an existing fixture upload, stable retry identity, late fixture-response isolation, expired allowance, mobile layout and offline fallback. Both real fixture browser suites explicitly select the nonbillable fixture profile even when live AI is enabled.

## Browser inspection

A portable happy-path check is retained after inspecting the actual rendered DOM:

```bash
# In an isolated QA environment with playwright installed and Chromium available:
FRAVLI_BASE_URL=http://localhost:18730 \
FRAVLI_TEST_VIDEO="$PWD/apps/studio/public/demo.mp4" \
FRAVLI_BROWSER_OUTPUT=/tmp/fravli-studio-qa \
python tests/browser_smoke.py
```

It uploads only the specified owned fixture, selects the nonbillable fixture profile, checks actual media/evidence and seeking, then deletes its own asset. The default video is the repository's geometric sample. Screenshots go outside Git. Capture waits for seek completion/media readiness and settled responsive navigation; a changed player time alone is insufficient playback evidence.


Use Playwright against the already-running Fravli gateway. First navigate, wait for network idle, inspect rendered controls and capture a screenshot; select controls by accessible roles/names discovered from that state. Do not substitute source-code inspection for a functioning browser flow.

1. Public `/` loads with truthful product copy and working studio CTA.
2. `/studio` presents an accessible file picker and persistent fixture-mode notice; upload the owned fixture.
3. Observe genuine stage transitions; reload during processing and verify the same review recovers.
4. Inspect actual video metadata/playback; click a finding and verify player time changes to the issue start without forced autoplay.
5. Check real extracted evidence, simulated labels and explicit missing coverage.
6. Exercise category/severity filters, theme toggle and navigation collapse using keyboard controls.
7. Repeat at narrow viewport; no clipped action or horizontally overflowing inspector.
8. Separate browser context cannot access another context's asset/review/evidence.
9. Check console/page errors and failed relevant requests; capture light/dark/portrait layouts as local QA artifacts.
10. Verify delete confirmation, cancel, invalid upload and empty/no-findings states where implemented. State unavailable paths explicitly.

## Recovery and resource checks

The master/integration owner operates **only** `docker compose -p fravli` resources. Before a recovery test, upload fixture media, then interrupt/restart only a Fravli worker or orchestrator. Verify the durable review finishes once; an expired lease/fence cannot publish duplicate results. Record actual terminal state and elapsed time. A successful happy path does not prove crash recovery.

Test outstanding cancellation/deletion followed by a restarted worker; no stale result or object resurrection. Verify only the gateway has a host listener and the media volume mounts exclusively on the media-store service. Inspect configured resource/upload/queue limits, pending object cleanup and error logs for leaked cookies, provider secrets or media paths. API and orchestrator must hold separate database roles/schema privileges; workers must have no database credentials.

Use a dedicated deterministic worker pause/failpoint for cancellation/recovery races when available. Do not accept a late terminal response as evidence that a cancellation test passed.

## Manual gate

The master records build, tests, independent review findings and remaining limitations in the milestone handoff. Mo tests the exact local URL before the milestone can be marked approved. Reference videos are available privately; reliable live inference and human adjudication remain separate from fixture plumbing success.


Targeted fixture UI regressions (controlled paired evidence, delete failure and review-creation cancellation): `python tests/browser_regressions.py`. This uses the same Playwright installation and `FRAVLI_BASE_URL` as the smoke test.

## 🔌 Connections needed

| Input | Why pending | Test enabled |
|---|---|---|
| Manual review | Local automated checks passed; Mo has not accepted M1 | Human UI and native-player validation |
| Foxelli media and labels | Received privately; model results/adjudication pending | Accuracy and timing evaluation |
| Explicit model access/budget | Fixture mode never invokes a model | Live inference, usage and latency |


## Audio, transcript and Anthropic slice

`tests/test_audio.py` uses actual synthetic WAVs; `services/tests/test_media_pipeline.py` checks real FFmpeg source offsets, delayed audio, missing audio and optional transcription failures. `tests/test_speech.py` mocks inference/network but validates real WAV parsing, total fetch deadline, resource bounds, auth and schema rejection. `tests/test_multimodal_review.py` checks per-category grounding, transcript-local story timestamps, truthful coverage, signal merging and Anthropic lease/count/reserve/generate ordering. `tests/test_anthropic.py` mocks all provider calls and hidden credential setup.

`python tests/browser_multimodal.py` intercepts every API request, uses owned media, and checks text evidence (no image URLs), transcript/issue seeking, truthful coverage, Anthropic default without an implicit call, and 320px layout. These tests are model-free. Optional actual speech and owned OpenRouter smoke evidence belongs in [the M2 slice runbook](../documents/17-AUDIO-STORY-ANTHROPIC.md); neither constitutes a Foxelli quality benchmark.

Visual quality correction contracts: `test_sampling.py` plus actual FFmpeg media tests cover cut cues, source offsets, static controls and fallback; `test_verification.py` covers verdict identity/visibility/occlusion rules; `test_verified_gateway.py` covers two-call admission, cancellation, cached results and held diagnostics. The opt-in PostgreSQL suite also verifies held audit data cannot enable replay or change the reservation. These are engineering checks; live perception and human reference adjudication are separate.
