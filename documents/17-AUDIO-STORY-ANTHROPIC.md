# Audio, dialogue and Anthropic — M2 build slice

> Current verified-profile accounting: up to two calls reserve $0.24 per review within the unchanged $2 lifetime cap. See [the later visual quality correction](18-VISUAL-QUALITY-CORRECTION.md); historical single-call measurements below remain unchanged.

December 2, 2026. Mo authorized continuing the build after the live visual review worked. The supplied email confirms Saturday December 5 submission, Anthropic as Foxelli's usual provider, an offered API key, and approximately 5–10 test videos of 1–2 minutes. The key has not arrived. These facts replace earlier deadline/provider assumptions; private correspondence remains outside Git.

## What this slice implements

The existing media worker extracts mono 16 kHz PCM from the first audio stream, aligned to the video's first presentation timestamp. It checks 20 ms windows for near-silence lasting at least two seconds and possible clipping lasting at least 100 ms. Findings are **listening candidates**, not proof of an editing mistake. Downmixing and source compression can hide defects; audio remains partial. No voice consistency, intelligibility or music judgment is claimed.

An optional eleventh runtime container, `speech`, transcribes the aligned audio with pinned faster-whisper tiny, CPU int8, one thread and one request at a time. Each request runs in a child that exits after completion or a 120-second timeout, releasing model memory. The container has a 768 MiB memory limit and one CPU; it does not load the old vision models. The model is prepared explicitly into a named volume. Runtime has internal networking only, a read-only model cache, no provider keys and no model downloads. A missing model, bad configuration, timeout or failed transcript preserves the visual review and reports missing story coverage.

Cloud visual profiles receive up to 24 sampled frames plus the available automatic transcript. The model can flag concrete within-episode dialogue/story contradictions, grounded in transcript IDs and timestamps. It must not infer missing series context, generic hook scores or audio/lip-sync quality. The transcript appears in the studio with click-to-seek segments and a transcription-error notice. Text/audio evidence is rendered as text rather than a broken image request. Automatic transcription and sparse visual coverage can miss or invent details; every finding still needs human review.

Schema-valid model suggestions with invented evidence, unsupported categories or invalid timestamps are omitted individually. The UI shows the omitted count; valid suggestions and independent audio observations can still be published. Strict malformed-response/schema failures still fail the model stage. Settling a valid response retains its full allowance reservation and records usage; it never refunds the reserved amount or triggers a retry.

Lip sync remains unsupported. A transcript does not measure audiovisual alignment. Dense temporal comparisons and a validated lip-sync detector remain separate work; this slice does not upgrade the three visual coverage categories to complete.

## Local speech setup

The base clone remains ten containers, with transcription disabled by default. From the repository:

```bash
python3 scripts/setup_speech.py
COMPOSE_PARALLEL_LIMIT=1 docker compose -p fravli build speech
# Explicit, one-time public model download; no customer media is sent.
docker compose -p fravli run --rm --no-deps speech-prepare
docker compose -p fravli --profile speech up -d --no-deps --wait speech
# Use the updated application images before enabling new reviews.
COMPOSE_PARALLEL_LIMIT=1 docker compose -p fravli build api orchestrator media-worker review-worker ai-gateway studio
docker compose -p fravli up -d --no-deps --wait api orchestrator media-worker review-worker ai-gateway studio
```

The helper adds/preserves a private speech credential and enables transcription in ignored `.env`; provider keys and spending limits are unchanged. Service liveness is separate from `/health/ready`'s `model_ready`. Set `ENABLE_TRANSCRIPTION=false`, recreate media-worker and stop only Fravli's speech service to disable it. Fixture reviews deliberately skip speech inference and never send a model request. Signal checks still execute during media preparation but fixture findings remain simulated.

The model revision is `Systran/faster-whisper-tiny@d90ca5fe260221311c53c58e660288d3deb8d356`. [Upstream implementation and CPU settings](https://github.com/SYSTRAN/faster-whisper). The separate hashed dependency lock resolves for Python 3.12 Linux ARM64 and AMD64; the current local runtime is ARM64. This is not an AMD64 release/deployment test.

## Connect the supplied Anthropic key when received

Do not put the key in chat, shell arguments, browser storage or Git.

```bash
python3 scripts/connect_anthropic.py
```

This hidden prompt writes only the private key. To enable the profile, set `ENABLE_ANTHROPIC=true` and `ENABLE_LIVE_AI=true` in `.env`, retain `ANTHROPIC_MODEL=claude-haiku-4-5-20251001`, and recreate API and AI gateway. A configured Anthropic profile becomes the studio default; otherwise the existing OpenRouter profile remains the default. Neither selection starts inference until an explicit user action.

The Anthropic adapter is implemented and mock-tested, but account compatibility and actual model results remain unvalidated until the key arrives. It supports text and images, not direct audio; local transcription supplies dialogue. [Model/modalities and prices](https://platform.claude.com/docs/en/models/haiku-4-5/overview), [structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs).

Before generation it checks the current job lease, then makes a free token-count request containing the actual frames/transcript/schema. **Free counting still transmits private evidence to Anthropic.** The count is approximate. Bounded input, a conservative token margin and a fixed December 2 price pin produce an estimated ceiling below the $.12 reservation; this is not a provider-invoice guarantee. The price pin expires December 9 UTC and fails closed until an operator reviews it. Payload and credential fingerprints prevent changing a counted request before generation. [Token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting), [vision limits](https://platform.claude.com/docs/en/build-with-claude/vision).

The existing **$2 shared lifetime** allowance covers both providers, including earlier calls and held failures. Per-review admission remains $.20; each selected cloud review reserves $.12. No automatic retry, fallback, tools or caching is enabled. Connecting another provider does not reset or increase the allowance. OpenRouter retains its separate live catalog/price checks. Restrict a supplied key at the provider account as an additional spending control.

## Validation and manual handoff

The offline checks exercise real synthetic WAVs/FFmpeg timestamp mapping, mocked provider schemas/errors/budget ordering, strict transcript and category evidence, no-audio and speech failure degradation, fixture isolation, and UI text evidence. These engineering checks do not establish accuracy on Foxelli's examples. The five-cut baseline, strategist-note classification and human adjudication remain pending; keep all samples/notes and raw reports private.

Manual test after the updated containers are running:

1. Upload a short video with clear speech using OpenRouter. Starting it consumes the normal $.12 reservation when admitted.
2. Expect audio **Partial**, story **Partial** only if a transcript and model review completed, and lip sync **Unsupported**.
3. Open **Automatic transcript**, inspect words against the audio and click a timestamp to seek. Incorrect transcription is a limitation to report, not a script to trust.
4. If there are audio/story candidates, inspect their quoted text/signal evidence and seek. Intentional silence should not be stated as a proven defect.
5. A silent/no-audio video must not fabricate a transcript. Speech failure must leave the visual review available with unsupported story coverage.
6. Existing reviews retain their original evidence; they are not retroactively upgraded. Create a new review for the new pipeline.

Pass: honest coverage, playable source, grounded text evidence/seek, bounded allowance and clear degraded states. Fail: invented transcript, story marked analyzed without one, text evidence requested as an image, or spending outside the shared ledger. M1 and M2 are not closed or tagged without Mo's explicit acceptance.

## Measured December 2 validation

- 188 unit/contract/decoder checks and 126 subtests passed. The opt-in database-race check was skipped in this run; the ledger itself was unchanged. Nine real API checks passed. Studio production/type builds and fixture, allowance, conversion and multimodal browser suites passed; browser model/failure results are intercepted, not live quality evidence.
- The first real transcription exposed a PyAV 19 incompatibility (`metadata_errors` removed). Pinned 18.1.1 and added an actual decoder compatibility regression. Model preparation initially needed a writable temporary Hugging Face cache; the one-shot tool now supplies one. Neither failure made a paid provider call.
- The owned 15-second spoken clip transcribed into two source-timed segments. The first direct smoke peaked at 277,471,232 bytes (~265 MiB) and returned to ~51 MiB. Across subsequent service requests, peak was 285,405,184 bytes (~272 MiB), below the 768 MiB limit. This measures the speech container, not total Mac/Docker overhead or four-minute worst-case memory.
- Two explicit paid owned pipeline attempts were made, with no automatic retry. The first reached valid transcription/audio but failed candidate evidence validation, retaining $.12 held. After candidate filtering, the second completed in 8.938 seconds including upload/polling: 24 frames, two transcript segments, audio/story partial, lip sync unsupported. Provider-reported successful cost $.0009679 (8,791 input / 222 output tokens). This does not account for the earlier failed call's unknown invoice.
- The second result contained a **false character-consistency claim on identical white frames**. Added a general check rejecting claimed visual changes when all referenced image hashes are identical. Offline replay of that frozen result rejects the false comparison and retains the two real silence observations. This replay spent nothing and is not another live result or proof of general precision. All live suggestions are visibly unverified; human quality evaluation is still required.
- Final shared ledger checkpoint: **$.36 allocated + $.48 held; $1.16 remaining**. Nothing was refunded/reset. No Foxelli episode was sent by this build's smoke tests. The user's preceding real upload is separate from these two owned attempts. Artifacts remain private under ignored `output/evals`; no Anthropic call or GCP deployment occurred.

## 🔌 Connections needed

| Item | Status | Live check enabled |
|---|---|---|
| Anthropic API key | Offered by Foxelli; pending | Account/model/schema compatibility and cost |
| Human review of supplied examples | Pending | Actual precision, recall and usefulness |
| Lip-sync detector | Not implemented | Validated audiovisual alignment |
| GCP release | Pending | External browser, recovery and local/cloud parity |
