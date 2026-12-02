# M2 follow-up: provider comparison and remaining scope gap

> December 3 allowance update: Mo requested more review headroom. The lifetime/daily cap was raised first to $10, then to $15 after a further request. Check the dashboard for the live remaining allowance; historical reservations are preserved. The figures below preserve the December 2 experiment.

December 2, 2026. **M2 remains open.** This follow-up does not replace the [frozen five-cut comparison](22-M2-LIVE-RESULTS.md), change its judgments, or establish human-confirmed accuracy. No GCP deployment or milestone approval occurred.

## What changed

- Episode audio findings may cite the direct audio source together with valid transcript segments. The earlier audio-only citation rule incorrectly discarded such records. Direct source audio, aligned time bounds and known evidence remain mandatory; transcript-only claims and frame citations cannot bypass them. Accepting a record structurally does not establish that the claimed sound defect exists.
- When an assessment is withheld, its displayed checks now describe the attempted validation neutrally. They no longer repeat the rejected allegation as an established finding. Original private model outputs remain intact. Policy: `findings-aligned-ratings-v3`.
- OpenRouter supports a startup-selected, allowlisted Claude Haiku 4.5 frame route alongside the default Gemini Flash Lite route. Haiku uses the existing OpenRouter connection; a separate Anthropic key is unnecessary for this route. Unknown models, changed pricing or unsupported episode/audio input fail closed. There is no automatic provider fallback or retry.

## Cost and routing contract

The operator allocated at most **$3 of the user-reported $3.48 provider balance** to this follow-up, leaving a $0.48 buffer. The lifetime app cap is **$8.72 = $5.72 historical reservations + $3 new headroom**. This is a conservative Fravli allowance, not a live provider wallet balance or an invoice. No old reservations or failed calls were erased, released or refunded, and no shared-account setting was changed.

The Haiku route pins `anthropic/claude-haiku-4.5` to the Anthropic endpoint. Its checked catalog prices are $1/million input tokens and $5/million output tokens. Bounding the entire 200,000-token context plus 2,048 output tokens yields **$0.21024 per call**. Fravli reserves $0.24 per call and **$0.48 for the initial review plus potential visual recheck**, even when the second call is not needed. Current price/capability metadata is checked before admission; any drift blocks inference. The request forbids fallback, tools, explicit cache writes and provider data collection under OpenRouter's routing contract. These controls are not a claim about independently audited upstream retention. Sources: [model endpoint catalog](https://openrouter.ai/api/v1/models/anthropic/claude-haiku-4.5/endpoints) and [provider-routing documentation](https://openrouter.ai/docs/guides/routing/provider-selection).

## Measured follow-up results

Each row is one fresh attempt, with no automatic retry. The owned clip is a 15-second synthetic dialogue negative control, not a quality benchmark. All six jobs finished with partial coverage.

| Run | Model/profile | Retained AI findings | Local silence warnings | Wall time | Provider-reported cost | Retained reservation |
|---|---|---:|---:|---:|---:|---:|
| Owned control | Lite episode | 0 | 0 | 15.531s | $0.0022917 | $0.44 |
| Cut03 | Lite episode | 0 | 0 | 118.403s | $0.004021 | $0.44 |
| Cut03 | Lite frames | 0 | 1 | 86.193s | $0.0018671 | $0.24 |
| Owned control | Haiku frames | 0 | 2 | 9.878s | $0.030662 | $0.48 |
| Cut03 | Haiku frames | 0 | 1 | 81.044s | $0.039395 | $0.48 |
| Cut04 | Haiku frames | 0 | 0 | 55.209s | $0.039291 | $0.48 |

**Total reported provider cost: $0.1175278; new reservations retained: $2.56.** Historical reservations plus these runs total **$8.28: $6.68 allocated + $1.60 held**, leaving **$0.44 under the $8.72 cap**. No additional paid test is scheduled. The user's reported provider balance has not been independently refreshed.

The Lite runs used `2aac02b`; Haiku runs used `9397ed4`. Both frame reviews of cut03 used `visual-dialogue-shot-v4`, the same source hash, identical selected JPEG hashes/timestamps (48 frames), the same transcript and the same sampling algorithm. Per-upload evidence UUIDs differ. Neither frame model generated an AI candidate on that cut; the surfaced warning came from the local signal checker. Haiku also generated no candidate on cut04. A single run per configuration cannot establish a model ranking or causal quality improvement. Avoiding past false claims while returning nothing does not demonstrate useful reference coverage.

The Lite episode run returned six structurally valid raw assessments and one audio candidate, which the old mixed-citation rule rejected. The audio rule is now corrected and tested, but the sound claim has **not** been confirmed by listening and the corrected episode path has not had another paid run. The same response deducted Story points without providing a corresponding actionable finding, so the score was correctly withheld. Schema validity does not establish semantic accuracy.

After the comparison, the runtime was restored to Lite with the episode profile enabled and the $0.44 per-review bound, preserving the existing workflow. Haiku remains an opt-in frame alternative; it is not promoted as a quality fix. Source data, notes, raw audits, input-parity checks and the follow-up summary remain in ignored `output/evals/m2-followup-20261202/`. The prior five-cut report remains unchanged except for a link to this later follow-up.

## Scope diagnosis

The frame reviewer requests concrete visual artifacts, character/prop changes and transcript contradictions. Much of the strategist feedback concerns editing, staging, performance, composition and communication of the story. Those are not interchangeable tasks. In one selected cut all five notes concern editorial or temporal judgments, with important local sequences absent from the sparse sample. A more capable still-image model cannot recover omitted motion evidence or reliably answer a task that the prompt excludes.

The second cut has 38 notes spanning editorial, temporal, mixed, context-dependent, still-visible and audio feedback. Its sample reaches some still-image typography/composition/compositing targets, but remains inadequate for several motion and performance judgments. These are assistant routing interpretations, not confirmed defects or a revised reference denominator. All 95 original notes remain in the primary evaluation ledger; none are discarded to inflate apparent coverage.

A separate, explicitly subjective editorial review should examine shot transitions, performance/reaction continuity, dialogue-to-image communication and pacing using sequences. It should remain distinct from technical defect claims and report evidence and uncertainty. This is the next design hypothesis, not a measured improvement or an implemented additional pass. Existing episode hook/pacing/end ratings do not yet demonstrate equivalent coverage.

## Local provider configuration

Fresh clones remain fixture-only. For an explicitly budgeted Haiku frame experiment, retain the existing private OpenRouter key and set these non-secret values in `.env`:

```dotenv
ENABLE_LIVE_AI=true
ENABLE_OPENROUTER=true
OPENROUTER_MODEL=anthropic/claude-haiku-4.5
OPENROUTER_CALL_RESERVATION_USD=0.24
REVIEW_BUDGET_USD=0.48
```

Keep the separately authorized lifetime/daily caps; changing a model is not permission to increase them. After active jobs finish, rebuild if source changed, then recreate the relevant services:

```bash
docker compose -p fravli build api orchestrator media-worker review-worker ai-gateway
docker compose -p fravli up -d --no-deps --wait api orchestrator media-worker review-worker ai-gateway
```

Haiku runs through `openrouter-frames`, receiving up to 48 sampled images and the available automatic transcript. The UI discloses the selected model, $0.48 minimum allowance and unavailable direct-audio episode profile. This is not the separate native `anthropic-frames` adapter, which uses a direct Anthropic key and a different 24-image bound. Haiku does not provide direct audio, lip-sync analysis or six-category rating parity.

To restore the existing Lite episode workflow, set `OPENROUTER_MODEL=google/gemini-2.5-flash-lite`, `OPENROUTER_CALL_RESERVATION_USD=0.12`, `REVIEW_BUDGET_USD=0.44`, and explicitly enable `ENABLE_OPENROUTER_EPISODE=true`, then recreate the services above. Preserve the ledger and lifetime cap. Historical reviews retain their original recorded outputs and are not silently rescored.

## Engineering validation

The broad suite passed **403 tests plus 126 subtests**; 11 opt-in tests were skipped. The nine real-stack API tests subsequently passed separately in 17.10 seconds, and all nine passed again in 9.62 seconds after restoring the Lite runtime configuration. The two PostgreSQL concurrency checks were not rerun. Independent adapter review and 69 targeted route/gateway tests found no code-level blocker. All five rebuilt backends matched the source hashes; all 11 services were healthy. No frontend code changed in this follow-up, so the prior UI evidence is historical rather than a new visual regression claim.

## 🔌 Connections needed

| Dependency | State | Enables |
|---|---|---|
| OpenRouter | Connected; Lite and Haiku routes live-tested | Bounded opt-in inference within the remaining allowance |
| Editorial/temporal review method | Existing sampling and prompts do not cover the reference feedback adequately | Next measured M2 implementation experiment |
| Human reference/finding adjudication | Judgments remain assistant-only; audio claim needs listening review | Confirmed semantic, actionability and timing metrics |
| GCP release | Not deployed; M3 follows the quality gate | Hosted access and deployment verification |
