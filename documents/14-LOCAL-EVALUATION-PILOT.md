# Local evaluation pilot — updated 2026-12-02

This pilot separates provider integration from reviewer accuracy. Mo authorized five sample reviews with a **$3 aggregate API ceiling including retries and verification**. The current experiment uses local Ollama; paid providers remain disabled and no cloud fallback occurs. Local electricity/hardware cost is not measured.

## Supplied examples now take priority

The supplied package was located in local downloads on December 2. Five exact first-annotated cuts are copied unchanged into ignored private storage, with source hashes, probes and raw notes preserved. The selected cuts contain 95 top-level notes plus one reply; the full package contains 21 cuts and 143 top-level notes plus two replies. All five are development/calibration inputs because feedback snippets have been inspected. No reference notes, bibles or cast images enter inference. See [the dataset-specific protocol](15-FOXELLI-EVALUATION-PROTOCOL.md).

One selected full cut lasts 209.962 seconds, with four notes after 180 seconds. This exposed both a hardcoded 360-frame extractor limit and an orchestrator manifest limit. The compatibility fix raises the default to 240 seconds, derives evidence bounds from duration, passes the configured limit to the orchestrator and exposes the server limit to the studio. A real 210-second synthetic decoder regression checks the ending and the orchestrator boundary; this remains engineering evidence, not a model benchmark.

## Earlier substitute inputs and reference limitations

Five AI short films were acquired as private research copies with source URLs, download metadata, original file checksums, transformed file checksums and timeline offsets. Three clips are for development; two are held out. All review inputs are below the original 180-second/300-MB caps. Two source Opus streams emitted decoder warnings; audio integrity remains unverified and the current model does not analyze audio.

These are substitutes, not Foxelli's serialized vertical micro-dramas or strategist notes. Three development clips share a creator. Reuse rights are unverified, so no source footage, extracted images or raw labels are published. The ignored corpus README contains exact provenance and caveats.

Independent assistant reviewers inspected 252 source frames across the three development clips before seeing model results. One provisional clothing-continuity reference was retained; uncertain anatomy, stylization, camera changes and defocus were excluded. Two development reference files are empty, which does **not** certify clean videos. Separate blinded reviewers also froze one provisional reference for each held-out clip without sharing their content with the prompt developer. All references and inspection dispositions were hashed before inference. Human adjudication is still needed; do not call agreement with these drafts Foxelli recall.

## Integration finding and correction

The initial owned six-second synthetic-clip run failed. Ollama logs showed a 4,096-token context truncating a 4,673-token input. A separate diagnostic returned empty final content after exhausting 4,096 output tokens with thinking enabled by default. Neither failure counts as a clean review or accuracy result.

The local adapter now explicitly requests a 16,384-token context, disables thinking, includes the output schema in both the prompt and structured-output parameter, and rejects output-limit exhaustion. Returned evidence IDs must belong to frames actually sent to the model. Logical call identity remains stable across prompt revisions to preserve crash/retry deduplication; usage records `ollama-visual-v2` separately. The Gemini request is unchanged. [Ollama thinking controls](https://docs.ollama.com/capabilities/thinking), [Context length](https://docs.ollama.com/context-length), [Structured outputs](https://docs.ollama.com/capabilities/structured-outputs).

The initial model was `qwen3-vl:2b`, digest `0635d9d857d497aeadba3d7d27485746c50554446f9f6ec01ef39788221adbe8`, Q4_K_M, running through local Ollama 0.15.4. This is a small engineering baseline, not a recommendation based on measured editorial accuracy. It receives at most eight sampled images; audio, lip-sync and complete motion coverage remain unsupported. [Model card](https://ollama.com/library/qwen3-vl:2b).

## Reproduction and evidence

Private artifacts live under `data/research-corpus/` and `output/evals/`; both are ignored. Keep the original failed run and diagnostic alongside later attempts. The corpus manifest contains only paths, hashes, split and anonymous episode IDs; references are never sent to inference. Experiment freezes include code/source hashes, model digest, request settings and prompt version.

Historical runner command for the earlier substitute corpus (not a recommendation to rerun the failed model):

```bash
python -m tools.evals run \
  --manifest data/research-corpus/manifest.json \
  --profile ollama-vision --split development \
  --output output/evals/LOCAL-RUN-ID \
  --base-url http://localhost:18730 --timeout 900
```

The private manifest is intentionally not in the public repository; other users supply their own authorized clips using the runner's documented schema. Default configuration still disables live providers. A future validated local profile would need Ollama, a compatible vision model, `ENABLE_LIVE_AI=true`, `ENABLE_OLLAMA=true`, `OLLAMA_MODEL` set to that validated model and a reachable configured `OLLAMA_BASE_URL`. Keep Gemini disabled for this local-only profile. Host model memory is outside Docker's container memory limits.

Follow-up diagnostics showed the initial `qwen3-vl:2b` alias resolves to the thinking variant and still exhausted output with `think=false` on the installed runtime. Its separate instruct tag could not be pulled: the registry requires a newer Ollama. These failures are retained. A compatible non-thinking `qwen2.5vl:3b` is the next local candidate; successful model download or available capability flags alone will not count as a passed review. [Qwen3 tags](https://ollama.com/library/qwen3-vl/tags), [Qwen2.5-VL model](https://ollama.com/library/qwen2.5vl:3b).

## December 2 local model outcome

The installed `qwen2.5vl:3b` on Ollama 0.15.4 did not complete a valid owned six-second review. The earlier interrupted run had reached the durable job deadline. A fresh default request failed after 133.9 seconds end-to-end; a request with `num_batch=32` failed after 126.5 seconds. The latter loaded the model in 52.6 seconds but still did not finish inference inside the request bound. Logs reported a 7.1 GiB compute graph and 10.6 GiB total model memory on this 16 GB workstation. Batch reduction did not reduce that graph; the experimental change was reverted. Failures are retained privately, and only the model used by this test was unloaded.

This does not prove that local inference is impossible or that Docker consumes its configured 8 GB ceiling: a later idle measurement showed roughly 0.8 GB across the ten app containers, excluding Docker VM/cache overhead. There is an upstream report of a similar Qwen2.5 vision allocation regression on different hardware; it is a lead, not a confirmed diagnosis for this Mac. [Ollama issue 13687](https://github.com/ollama/ollama/issues/13687). A smaller model or isolated newer runtime remains an untested alternative. The current gateway model timeout is 120 seconds; longer timeouts would change latency acceptance and would not by themselves establish correctness.

Live local flags are disabled before handoff; paid providers remain disabled. Mo initially asked to hold off on the direct API-key route, then requested an existing OpenRouter key. That credential is now stored privately and accepted by a metadata-only authentication check; no generation request or media upload was made. OpenRouter inference integration and campaign enforcement remain pending. No new runtime installation or model download is implied by that discussion. No actual episode has a completed AI benchmark or accuracy score, and API spending remains $0.

## Full-cut fixture validation — December 2

All five selected cuts completed the production API pipeline with the expected `partial` fixture status, real decoding/proxies/evidence, explicitly simulated findings and zero model calls. This is media compatibility evidence only. The runner requested deletion of every test asset after saving its report.

| Anonymous cut | Decoded video duration | Evidence frames | Last evidence time | End-to-end wall time |
|---|---:|---:|---:|---:|
| foxelli_01 | 155.033 s | 311 | 155.000 s | 88.473 s |
| foxelli_02 | 156.000 s | 312 | 155.500 s | 99.114 s |
| foxelli_03 | 165.333 s | 331 | 165.000 s | 61.865 s |
| foxelli_04 | 87.267 s | 175 | 87.000 s | 40.350 s |
| foxelli_05 | 209.958 s | 420 | 209.500 s | 76.718 s |

Decoded video-stream duration can differ slightly from container duration; source timestamps and raw annotation times remain preserved. The last cut has evidence after 209 seconds, so its ending is not lost at the old 180-second ceiling. Queue/upload/decode/storage/polling contribute to these times; they are not inference latency. The existing eight real API regression tests also passed. All 46 unit/contract/decoder tests and 47 subtests passed; the studio production build/type check passed. Independent review caught and resolved the orchestrator's separate duration/frame limits. No new browser visual inspection was performed for the duration-label-only change.

## 🔌 Connections needed

| Input | Enables |
|---|---|
| Human adjudication of received notes and future outputs | Reference accuracy and timecode metrics |
| Sponsored API key and campaign cap implementation | Optional paid comparison within the $3 total |
| Verified sample rights | Public demo inclusion or redistribution |
