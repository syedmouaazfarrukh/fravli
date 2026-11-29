# Research sources and skill selection

Research date: 2026-11-29. Sources establish documented capabilities and useful engineering practices; they do not establish Fravli's accuracy, account access or production readiness.

## How skills were selected

Prioritize maintainer provenance, relevance to the actual stack, inspectable instructions and a small dependency footprint. Popularity and marketplace star counts are not quality evidence. Skills assist the coding agent; they are not runtime dependencies and cannot replace measured video evaluation.

| Skill/source | Decision | Role and limits |
|---|---|---|
| [Fravli AI video app design](../.agents/skills/ai-video-app-design/SKILL.md) | Created in this repository and installed locally | Reusable research, architecture, evaluation and update workflow; deployment requires its own scope |
| [Anthropic webapp-testing](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/webapp-testing) | Installed at pinned revision | Browser verification of upload, polling, error states and seeking; wait on actual state assertions for a polling UI, rather than assuming network-idle is the success condition |
| [OpenAI security-best-practices](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/security-best-practices) | Installed at pinned revision | Targeted Python/TypeScript review of uploads, secrets, endpoint routing and access during implementation; no security audit of nonexistent app code claimed |
| Bundled PDF skill | Already available; used for source brief | Read/extract and visually inspect the two-page brief; confidential source stays local |
| Bundled Skill Creator/Installer | Used for this task | Create/validate the reusable skill; install selected upstream helpers |
| Bundled OpenAI Docs | Used for provider research | Official vision API capability checks; does not make OpenAI mandatory |
| Bundled Imagegen | Used for requested visual design | Built-in tool generated logo, studio concept and illustrated architecture; prompts retained in `documents/assets/PROMPTS.md`; no app state implied |
| Existing local `gcp-deploy` skill | Reviewed; not executed or copied wholesale | Useful VM/Compose/Caddy pattern, but historical pricing, token-in-URL examples and global prune suggestions are unsuitable defaults |
| [Google Cloud Run skill](https://github.com/GoogleCloudPlatform/cloud-run-mcp/tree/7fec3954ca060b3491f6262b9e9bc15333d7f15e/skills/cloud-run) | Reviewed; not installed | Official CLI-oriented guidance, relevant only if the managed-cloud path is later selected |

Installed third-party skills retain their upstream files/licenses in the personal skills directory; they are not vendored into this repo. Their pinned revisions are recorded above. Future updates require reviewing diffs, not silently replacing the pinned snapshot. No helper script, provider call or deployment from those skills was executed during this research.

The custom skill source is `.agents/skills/ai-video-app-design/`; this workstation's personal skill entry points to that folder. A new machine can copy the folder to its supported skills directory. The source includes no personal absolute paths or credentials. New local skills are available to the assistant from the next turn.

## Primary technical sources

| Source | Design implication |
|---|---|
| [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html) | Deterministic extraction, crops and audio signals; filtering alone does not establish editorial errors |
| [PySceneDetect detectors](https://www.scenedetect.com/api/) | Use shot structure; adaptive detection can reduce motion-induced false cuts |
| [Gemini video understanding](https://ai.google.dev/gemini-api/docs/video-understanding) | Native video route, explicit sampling/clip settings; inspect actual retained evidence |
| [Gemini 3.8 Flash](https://aistudio.google.com/docs/models/gemini-3.8-flash) | Recommended first multimodal candidate; no Fravli benchmark yet |
| [Gemini 3.1 Pro Preview](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-pro-preview) | Optional verifier experiment, with preview availability risk |
| [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing) | Dated token rates and paid/free data-use distinction; refresh before spending |
| [OpenAI vision](https://developers.openai.com/api/docs/guides/images-vision) | Image comparisons/crops; account for small-text and spatial limitations |
| [Anthropic vision](https://platform.claude.com/docs/en/build-with-claude/vision) | Alternative image adapter; validate selected model's input limits |
| [Ollama vision](https://docs.ollama.com/capabilities/vision) | Local image inference needs an image-capable model |
| [vLLM multimodal inputs](https://docs.vllm.ai/en/latest/features/multimodal_inputs/) | Self-hosted serving is model-specific; compatibility must be tested |
| [WhisperX](https://github.com/m-bain/whisperX) | Optional local aligned transcription/diarization candidate; heavy dependencies and model access need separate assessment; not a lip-sync detector |
| [VBench](https://github.com/Vchitect/VBench) | Secondary video-quality dimensions; no substitute for timecoded strategist-note matching |
| [Docker production Compose](https://docs.docker.com/compose/how-tos/production/) | Share service architecture, make production configuration explicit |
| [Compose networking](https://docs.docker.com/compose/how-tos/networking/) | Service DNS and explicit private networks; reviewed again for the container revision |
| [Docker multi-platform builds](https://docs.docker.com/build/building/multi-platform/) | ARM64 local and AMD64 release artifacts need platform-specific verification |
| [Next.js basePath](https://nextjs.org/docs/app/api-reference/config/next-config-js/basePath) | `/studio` is a build-time prefix; retain it through gateway routing and asset links |
| [Compute Engine containers](https://docs.cloud.google.com/compute/docs/containers) | Avoid the deprecated container-startup agent; use maintained OS startup tooling |
| [Artifact Registry](https://docs.cloud.google.com/artifact-registry/docs/docker/pushing-and-pulling) | Store/retrieve released image digests with scoped permissions |
| [Secret Manager](https://docs.cloud.google.com/secret-manager/docs/best-practices) | Least privilege and platform credentials rather than embedded keys |
| [GCP network pricing](https://cloud.google.com/vpc/network-pricing) | Include external IP/egress in the estimate; old free-IP assumptions are stale |
| [Cloud Run service timeouts](https://docs.cloud.google.com/run/docs/configuring/request-timeout) | Short API request lifecycle; a long timeout is not durable job orchestration |
| [Cloud Run Jobs](https://docs.cloud.google.com/run/docs/create-jobs) | Alternative eventual worker execution path |
| [GCS signed URLs](https://docs.cloud.google.com/storage/docs/access-control/signed-urls) | Private objects with temporary scoped media access in a later storage adapter |

The FFmpeg documentation was inspected during the initial approach session; a later web fetch timed out. Other linked sources were fetched during this research. None substitutes for tests against the versions actually installed at implementation time.

## Deliberate limitations

No video-review inference, synthetic accuracy results, cloud provisioning, model-weight downloads or customer-data publication occurred. Requested visual concepts were generated separately with the built-in image tool. Three sample episodes remain absent. Current model documentation can change; model IDs and prices are recommendations, not promises of account availability. The original email deadline is not reconstructed as a confirmed date.

No scheduled updates were created. The decision register and implementation change checklist support progress reports during active work and future sessions.

## 🔌 Connections needed

| Item | Why pending | Input | Verification |
|---|---|---|---|
| Evaluation data | Not supplied | Media + strategist labels | Validate design hypotheses |
| Model access | Research only | Credentials/runtime and spend approval | Capability and cost checks |
| GCP environment | Project deferred | Project/region/domain | Deployment verification |
