# Fravli — Foxelli submission guide

December 5, 2026. **Demo release in progress; M2 quality work remains open.** Deployment is authorized for today's submission without implying that the quality milestone has passed.

| Deliverable | Location / state |
|---|---|
| Source and local setup | [GitHub repository](https://github.com/syedmouaazfarrukh/fravli) and commands below |
| Hosted studio | Pending successful HTTPS and external workflow verification; no live URL is claimed yet |
| Release checks | [M3 deployment handoff](milestones/M3.md) |
| Evaluation evidence | [Five-cut results](22-M2-LIVE-RESULTS.md), [provider comparison](23-M2-PROVIDER-COMPARISON.md), [latest scoring fix](24-ASSESSMENT-CITATION-FIX.md) |

## Try the product

Open the studio, choose **New review**, upload a video, and explicitly select an available live profile for AI analysis. Start with one 1–2 minute episode; MP4/MOV/WebM files are limited to 300 MB and 240 seconds. Check the displayed demo allowance before starting. The allowance is shared across demo users and records conservative reservations; it is not the provider's wallet balance. An exhausted allowance blocks new paid reviews, while the free fixture remains available.

After processing, click a finding or evidence timestamp to seek the original video. Open a criterion card for its evidence, scope, limitations and Foxelli provenance; use the **Transcript** and **Coverage** tabs for details. Keep the same browser session to return through Library. Guest access is browser-specific, lasts seven days, and is not an account or a shareable review link. Clearing cookies loses access. Delete test assets through the UI when finished.

**Try a sample / fixture** exercises upload, decoding, playback and simulated notes without a model key. It is not an accuracy test. A partial result, an empty findings list or a 5/5 provisional card does not certify that the episode is correct. “Not assessed” means the run did not retain a supported category rating; its reason remains visible rather than being replaced with an invented score.

## Run locally

Install Git, Python 3 and Docker Desktop/Engine with Compose v2. Start Docker, then run:

```bash
git clone https://github.com/syedmouaazfarrukh/fravli.git
cd fravli
python3 scripts/setup.py
docker compose -p fravli build
docker compose -p fravli up -d --wait db media-store
docker compose -p fravli run --build --rm migrate
docker compose -p fravli up -d --wait
curl --fail http://localhost:18730/api/health/ready
```

Open **http://localhost:18730/studio/new**. Setup generates private local credentials in ignored `.env`, preserving an existing file. Fresh clones default to fixture mode; no API key or host application dependencies are needed for that flow. Initial builds require internet access. If port 18730 is occupied, change both `FRAVLI_HTTP_PORT` and `APP_ORIGIN` in `.env`.

```bash
# Inspect or stop only Fravli; stopping preserves its database and media.
docker compose -p fravli ps
docker compose -p fravli stop
```

Do not use `down -v` as normal shutdown: it deletes persistent data. Local deployment does not make cloud inference local; the selected live profile sends its documented evidence to the configured provider.

## AI connections

Hosted reviewers use the operator's configured connection and allowance. Browser-based bring-your-own-key is not implemented. For a local installation, configure keys privately on the server and deliberately enable the relevant flags in `.env`; never put keys in chat, screenshots, Git or browser code.

| Profile | Evidence / scope | Setup |
|---|---|---|
| `fixture` | Simulated findings; real media pipeline | Default; no key or model charge |
| `openrouter-episode` | Gemini Flash Lite: selected context/detail/dense frames plus direct audio; six provisional category assessments | Existing operator connection for the demo; [configuration and controls](16-DEMO-ALLOWANCE.md), [episode contract](20-EPISODE-ASSESSMENT.md) |
| `openrouter-frames` | Sampled images and available transcript; Gemini Flash Lite or the allowlisted Claude Haiku route | [Exact Lite/Haiku configuration](23-M2-PROVIDER-COMPARISON.md#local-provider-configuration); Haiku is frame-only, not episode/audio parity |
| `anthropic-frames` | Direct Anthropic connection; sampled images and available transcript | `python3 scripts/connect_anthropic.py` saves a key with hidden input; [enablement instructions](17-AUDIO-STORY-ANTHROPIC.md). Direct-account validation remains separate from the tested OpenRouter route |

Optional Gemini and Ollama frame adapters also exist. Local Ollama is disabled on the development Mac after reliability and memory-pressure failures; it is not the recommended submission path. Changing a model does not authorize raising the spending ceiling. Apply configured services only after active jobs finish, using the provider runbook. No automatic provider fallback is used.

## Approach and accuracy note

Fravli separates the browser studio, API, durable workflow orchestration, media preparation, review logic, provider gateway, private media storage and PostgreSQL into Docker services. Caddy supplies one browser entry point; the same application can run locally or on a dedicated GCP VM. The upload alone supplies inference context; strategist notes are kept out of model requests.

The pipeline extracts source-aligned evidence with FFmpeg, samples shots, prepares larger detail images and bounded dense windows, and optionally transcribes speech. The experimental episode route adds direct audio. Structured findings must cite supplied evidence and valid times. A separate model pass challenges visual claims; contradictory ratings and unsupported deductions are withheld. These checks reduce certain failure modes but do not establish perceptual truth.

The five-cut calibration comparison did **not** demonstrate adequate coverage of the supplied strategist feedback. It produced false or nonactionable claims, missed feedback and one failed candidate run. A subsequent bounded Lite/Haiku comparison also failed to demonstrate improved coverage. Still-image sampling misses motion and editorial context; changing the provider did not solve that evidence/task mismatch. Lip sync remains experimental, with no calibrated phoneme-alignment detector. Audio and story judgments need human review. The later citation-limit correction repairs avoidable loss of scores, not these broader quality limitations.

Foxelli's evaluator rubric is **issues found 40%, false positives 25%, approach 15%, timecodes 10%, cost/speed 10%**. The clickable 1–5 cards instead describe a video's provisional category assessment; they are not this evaluator grade. All supplied examples were used as calibration data, so no held-out accuracy, human-confirmed precision/recall or invented overall Foxelli grade is claimed. Original notes, source media and private audits remain outside public Git. The linked reports preserve measured runtime/cost, failures and limitations.

## Recommended evaluation

1. Use the exact source cut associated with its strategist notes. Select a live profile rather than fixture, and retain the result even if the run fails or returns no findings.
2. Inspect every finding against the source, including its timing and plausible alternative explanations. Verify provisional scores by opening their evidence; do not treat a model's own confidence as accuracy.
3. Compare against every original note, recording addressed, partly addressed, missed and unresolved cases. Count false positives and duplicates as well as useful findings; keep subjective editorial disagreements explicit.
4. Record the profile/model, source version, run status, time and cost. The [evaluation protocol](15-FOXELLI-EVALUATION-PROTOCOL.md) and [CLI](../tools/evals/README.md) support reproducible comparison. A fixture smoke test establishes engineering behavior only.

## Submission email draft — not sent

Replace the bracketed URL only after the hosted checks pass.

> Hi Lina,
>
> Thank you again for the examples and the extended deadline. Here is Fravli, my episode-reviewer submission:
>
> Live demo: [verified HTTPS studio URL]
>
> Repository and local setup: https://github.com/syedmouaazfarrukh/fravli
>
> The demo accepts a video and presents timestamped findings, evidence and provisional category assessments. It includes a configured AI connection with a limited shared demo allowance; no API key is needed to try that connection. A direct Anthropic connection can also be configured locally with your own key.
>
> The submission guide explains the approach, testing results and limitations. The evaluation did not yet demonstrate reliable coverage of all strategist feedback, so partial and unassessed categories are shown explicitly rather than treated as passes.
>
> Best,
> Mouaaz

## 🔌 Connections needed

| Item | State / remaining verification |
|---|---|
| Hosted URL | Deployment in progress; external HTTPS, upload, review and seek checks required before sending |
| Demo inference | Operator-managed provider and remaining allowance must be verified on the host; no browser key entry |
| Direct Anthropic key | Optional for a separate locally configured provider test; does not provide direct-audio parity |
| Quality acceptance | Human adjudication and stronger temporal/editorial coverage remain open; deployment is not M2 approval |
