# First live review

> December 2 implementation update: the operator-managed OpenRouter adapter, $2 lifetime allowance and user-facing error states are implemented. Use [the current allowance runbook](16-DEMO-ALLOWANCE.md). BYOK and invite quotas below remain planned; older key/campaign-control gaps and Gemini-only setup instructions are historical.


> **Campaign status, 2026-12-02:** Mo has asked to hold off on the API-key route while resolving local inference. The enablement settings below are an earlier single-review procedure, not authorization or adequate enforcement for the accepted $3 lifetime five-video campaign. Do not execute paid steps for that campaign until its cumulative admission control is implemented and the provider route is resumed. Key storage/metadata checks alone never enable inference. See [the current provider plan](12-PROVIDER-AND-DEMO-PLAN.md).


The Gemini sampled-frame adapter is implemented. This procedure connects an operator's account and tests that adapter through the real pipeline. It does not establish review accuracy, complete video/audio coverage, or M1 manual acceptance.

## 1. Add the key privately

Create an API key in [Google AI Studio](https://aistudio.google.com/api-keys) using the account/project you intend to pay for. The current recommendation remains `gemini-3.8-flash`; Google documents image input and structured output support, but your account access must be tested. [Model documentation](https://aistudio.google.com/docs/models/gemini-3.8-flash)

From the repository root in your own terminal:

```bash
python3 scripts/connect_gemini.py
```

The hidden prompt stores only `GEMINI_API_KEY` in ignored `.env`, with permissions 0600. It preserves other settings, rejects dotenv metacharacters, removes duplicate key assignments and replaces the file atomically. It makes no network request and does not restart services or turn live inference on. Do not paste the key in chat, a command argument or GitHub.

## 2. Check model access without sending a video

```bash
docker compose -p fravli run --rm --no-deps --build ai-gateway \
  python -m fravli.provider_check
```

This temporary container receives the current configured key and sends one metadata GET to Google's fixed model endpoint. It does not call `generateContent`, upload media, follow redirects or retry. It leaves running services unchanged. [Models API](https://aistudio.google.com/api-reference/models)

Expected: `status: metadata_ok`, `generation_calls: 0`, `media_uploaded: false`. A missing key, inaccessible model, unsupported method or network failure produces a nonzero exit and a redacted diagnosis. Provider response bodies and credentials are never printed. Metadata success does **not** prove generation quota, billing readiness, image understanding or schema compatibility.

## 3. Enable the agreed pilot configuration

Before this step, agree the provider/spend settings with the operator. For a first pilot, recommend one review with a $2 reservation and $2 total daily admission budget. These are application admission limits, not guaranteed provider invoice caps. A failed/ambiguous model request retains its reservation and must not be automatically retried.

Set these values in private `.env` using a local editor:

```dotenv
ENABLE_LIVE_AI=true
ENABLE_GEMINI=true
ENABLE_OLLAMA=false
GEMINI_MODEL=gemini-3.8-flash
MODEL_CALL_RESERVATION_USD=2
REVIEW_BUDGET_USD=2
DAILY_BUDGET_USD=2
```

Do this while no reviews are active, then apply only the relevant services:

```bash
docker compose -p fravli up -d --no-deps --force-recreate --wait api ai-gateway orchestrator
```

The key stays in the AI gateway; API and orchestrator receive only the settings they need. Docker shell environment overrides can take precedence over `.env`; avoid exporting competing `GEMINI_*` or live/budget variables. Never print the interpolated Compose configuration.

## 4. Run one owned sample through the studio

1. Open [the studio](http://localhost:18730/studio/new), select **Gemini · sampled frames**, and upload `apps/studio/public/demo.mp4`. This generated geometric clip is safe for an initial connectivity check; it is not a quality benchmark.
2. Wait for the review to finish. Expected terminal state is **partial**, since M1 inspects sampled still images and does not validate audio, lip-sync or full motion.
3. From the review page URL, copy the review ID and open `http://localhost:18730/api/reviews/REVIEW_ID` in another tab of the same browser/session (use the same hostname as your studio). Inspect the JSON `usage` field; the current studio does not render this full diagnostic data. Confirm live Gemini inference, one provider call, the model/version where returned, token usage and sampled-frame count. `estimated_cost_usd` stays null until reconciled against actual pricing/usage; it must not appear as zero.
4. Zero findings are acceptable for this clip. Any emitted findings must be marked `baseline_unverified`, reference actual evidence and seek to the right moment. No simulated fixture note should appear.
5. Record the source revision, model/version, usage, elapsed time, terminal status and any schema/evidence failure in ignored `output/`. An empty list verifies neither accuracy nor that the clip is flawless. Inspect real episodes separately when Foxelli supplies them.
6. If the call fails, inspect the redacted application error and account configuration. Do not repeatedly resubmit: each new review may incur another charge, and an ambiguous first call retains its reservation.

For a reproducible API-driven run, use the existing [evaluation runner](../tools/evals/README.md) with a private one-episode manifest and `--profile gemini-frames`. It follows the same admission rules. Human annotations are never sent to the provider.

After the pilot, disable new live reviews by setting `ENABLE_LIVE_AI=false` and `ENABLE_GEMINI=false` and repeating the three-service recreate command when no review is active. Already-dispatched provider work can still complete and incur cost.

## 🔌 Connections needed

| Item | Current gap | Verification enabled |
|---|---|---|
| Gemini key/account | No key configured at handoff | Metadata access, then real adapter smoke test |
| Campaign spending enforcement | $3 aggregate accepted; lifetime control unimplemented and API route on hold | Paid review only after controls and route are resolved |
| Foxelli episodes and notes | Not received | Human-scored accuracy and timecode evaluation |
