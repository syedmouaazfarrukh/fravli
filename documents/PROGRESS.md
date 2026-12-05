# Fravli progress

> Current: submission email sent by Mo to Lina, confirmed December 6; awaiting feedback and the funded Anthropic test. Hosted session Anthropic key entry deployed and engineering-tested December 6. Operator-funded inference remains disabled; funded Anthropic validation and M2 quality/M3 approval remain open. [Connection and checks](27-SESSION-ANTHROPIC.md).

## 2026-11-29: planning session

- Created the new Fravli product folder.
- Read both pages of Foxelli's brief, including visual inspection.
- Preserved the PDF locally under `source/`; excluded confidential source materials from future Git tracking.
- Drafted an evidence-driven approach, evaluation protocol and three-day implementation sequence.
- Asked where to find the three example episodes and strategist notes.
- No implementation, benchmark results, remote repository, deployment or milestone approval.

Next: Mo reviews the approach; locate sample assets; then prepare the compact implementation doc set and start M0 under the agreed scope.

2026-11-29 update: Mo confirmed Foxelli did not send the three example episodes or strategist notes. Drafted a short email for Mo to request them from Lina; no email sent. Sample-dependent benchmarking remains pending.

2026-11-29 naming decision: Mo selected **Fravli** and requested the folder be prepared. Renamed the existing project folder in place, updated product references and the proposed Compose name to `fravli`, and preserved the original PDF and planning documents. Added project startup guidance in AGENTS.md. The exact `fravli.com` domain had no registry record during this session's RDAP/WHOIS checks; no domain was purchased and no trademark clearance was performed. Naming is approved; implementation milestones remain unapproved.

## 2026-11-29: repository setup

Mo selected `https://github.com/syedmouaazfarrukh/fravli.git`. Verified the remote is empty and public. Initial planning commit `46da600` was pushed to `main`; local HEAD and the live remote ref were verified identical. Confidential source materials and local assistant continuity files are excluded from tracking. No application tests apply to this documentation-only setup.

## 2026-11-29: research and architecture blueprint

Mo requested a system-architect blueprint, a proper README, local and GCP run paths, model portability, video/reviewer evaluations, useful skills and a reusable research/design skill. Mo selected a dedicated GCP VM in a project to be chosen later and delegated the model/budget recommendation.

Created the README entry point and compact product, architecture, stack, milestone, evaluation, operations, UI and research docs. Recommendations: Gemini 3.8 Flash first, optional Pro Preview verifier experiment; $0.50/review target, $2 admission limit and $30 initial experiment allowance, all pending actual access/measurement and spending authorization. No model API was called.

Created the portable `ai-video-app-design` skill and installed pinned `webapp-testing` and `security-best-practices` helpers locally. Captured sources, capability boundaries, job recovery, evidence/timestamp handling and the update checklist. Preserved the initial approach as historical rationale.

All application commands are explicitly planned. No app code, Compose runtime, deployment or real benchmark exists. Samples are still missing. Next: review/accept remaining design choices, connect the sample and inference inputs, then start M1 under the milestone rhythm. Validation completed: custom skill validator passed; 16 Markdown files and 34 relative links checked; three JSON/YAML examples parsed; all three architecture diagrams passed Mermaid parsing; original PDF bytes unchanged; confidential media, credentials and local continuity files remain ignored. No application or live-model tests were run because the implementation does not exist.

## 2026-11-29: container architecture and visual product direction

Mo requested separate container responsibilities, a public marketing container, illustrated architecture, logo/studio design and a four-role implementation team. Revised the proposal to ten persistent services: gateway, marketing, studio, API, orchestrator, media worker, review worker, AI gateway, private media store and PostgreSQL. Evaluation/migrations remain on-demand; local inference is optional. Local Docker Desktop and dedicated GCP VM now share this service topology, with separate environment data/secrets and platform-specific release verification.

Added requested light/dark studio direction, collapsible sidebar, portrait/landscape canvas, timeline and evidence inspector. Preserved Foxelli's guest upload/review/seek slice. Accounts/library/coaching are requested expansion; AI editing is later. Recorded master, product, marketing and independent reviewer responsibilities under the existing nine-step milestone rhythm; no application build started.

Generated four project assets with the built-in image tool: logo concept, studio concept, container inventory and logical review flow. Saved prompts and created a six-page visual blueprint PDF with its regeneration utility. Visuals are design concepts with illustrative data, not working screenshots or accuracy evidence. Used architecture/product delegates and an independent design reviewer. Fixed all four review findings: partial coverage semantics, database readiness before migrations, evaluation through production services, and durable provider-resource cleanup including crash gaps.

Validation: 18 Markdown files, 60 local links, three JSON/YAML examples, two Mermaid diagrams and the reusable skill validator passed. All six PDF pages rendered and were visually inspected; four image assets were inspected. Original source PDF remains byte-identical and ignored; credentials, media and continuity remain excluded. Runtime, live video-review model and deployment tests do not apply yet. Next: use Mo's visual/architecture feedback for the implementation handoff, then run M1 under the agreed rhythm; actual accuracy awaits the missing sample set.

## 2026-11-29–30: M1 local implementation and manual handoff

Mo authorized implementation after the container/visual blueprint. Built the ten-service Compose application, separate marketing/studio Next.js apps, original SVG mark, real FFmpeg source-aligned evidence/playback, private guest sessions, durable jobs/leases/outboxes, cancellation/deletion, fixture and opt-in Gemini/Ollama image adapters, and an API-driven evaluation CLI. Master, backend, marketing and independent reviewer roles worked in parallel with separate file ownership.

Validation: 34 unit/contract/decoder tests plus eight real gateway API integration tests passed; browser upload/evidence/seek/playback/reload/theme/responsive flow passed; evaluation container used fixture mode with zero provider calls. Actual media-worker SIGKILL recovered after the natural lease expiry with a new fence, stale heartbeat rejection and one published result. Schema isolation, durable media tombstones and deletion retries were checked. Clean source export with fresh credentials/empty volumes passed the startup/migration and eight API tests using the existing Docker cache. Stopping its marketing container preserved studio/API access. Temporary test resources were removed; the main ten containers remain healthy on localhost:18730.

Runtime screenshots and portable tests are retained; [M1 handoff](milestones/M1.md) records detailed evidence, audit fixes, limits and manual steps. README/local runbook now contain executable instructions and distinguish implemented baseline from target architecture. The visual PDF remains the design reference. The private brief, real media/annotations, `.env` and local continuity remain ignored. No cloud deployment, live inference call or real accuracy measurement occurred.

M1 is **awaiting Mo's manual test**, not closed or tagged. Live adapter validation is separately pending access/authorization; real benchmark work still needs Foxelli examples and strategist notes. Accounts, cross-device library, coaching and AI editing remain later milestones. Next: address Mo's local review, connect the missing inputs, and advance through the existing approval rhythm.


## 2026-11-30: upload 403 correction

Mo's manual upload used `http://127.0.0.1:18730`, while APP_ORIGIN was `http://localhost:18730`. Reproduced `/api/assets` returning 403 with “Request origin does not match this deployment”. The API now allows these two explicit loopback names on the configured scheme/port only when configured for a local deployment. Hosted origins remain exact; session ownership and CSRF validation are unchanged. No wildcard or request-derived host trust was added.

Rebuilt/recreated only the API and verified its running allowlist. Independent code review found no blocker. Three origin regression tests (16 subcases), the full 37-test unit/contract/decoder suite, all eight real API tests through 127.0.0.1, and browser upload/review/playback flows through both local names passed. The first numeric-host browser run timed out during concurrently launched upload suites; the isolated rerun passed. Run browser suites sequentially to avoid contention with the single upload slot. M1 still awaits manual acceptance; live inference remains disabled.

## 2026-11-30: first live-provider connection preparation

Mo asked to proceed after the next-step handoff. Added `scripts/connect_gemini.py` for hidden-terminal key entry into ignored, mode-0600 `.env`, preserving other configuration; it does not enable live calls or restart containers. Added the operator-only `fravli.provider_check` command, which checks Gemini model metadata through the AI gateway image without generation or media upload. Added the exact connection, pilot budget and live-review rubric in [First live review](11-FIRST-LIVE-REVIEW.md). The recommended first pilot reserves $2 per review against a $2 daily admission budget; this is not a provider invoice guarantee or enabled spending authorization.

Validation: all 43 unit/contract/decoder checks passed (47 subtests); eight integration checks skipped because this run did not select the real-stack fixture suite. Six new setup tests cover credential preservation/permissions, invalid input/symlink rejection, noninteractive/echo-fallback refusal, metadata-only HTTP and error redaction. The Docker one-off built successfully and returned the expected `missing_key` / zero generation calls / no uploaded media; all ten running services remained healthy. Independent review found no blockers; its suggestions to reject dot-segment model IDs, require list-valued generation methods and test hidden-input failure were applied. No provider credential is currently configured, no provider request was sent, and no live flags or budgets were changed. M1 remains unclosed; this prepares the existing adapter, not the M2 quality pipeline.

## 2026-11-30: hosting preflight, private corpus and local adapter repair

Mo authorized setup in the existing MARKY project and confirmed a $3 total budget for all five evaluation videos, including retries. Read-only inspection verified project ownership and enabled billing, but not credit balance/expiry. Mo waived waiting for billing-account visibility. No cloud resources, APIs, billing plans or existing MARKY services were changed. Gmail access remains unavailable; the saved correspondence summary uses only the supplied thread.

Prepared five private substitute AI films with source/transformation hashes, three development/two held-out clips and independent provisional references. These are not Foxelli examples or human gold, and their unverified reuse rights preclude public demo inclusion. Paid model access remains disabled. The local-model attempt exposed context truncation and output exhaustion on the installed Qwen3 thinking variant; failed attempts are preserved. Added explicit Ollama context/schema/thinking settings, output-exhaustion rejection and validation against only the frames actually sent. Logical call IDs remain stable across prompt changes.

Independent code review cleared the fixes. Validation: 45 unit/contract/decoder tests and 47 subtests passed; all 8 real API integration tests passed separately; all 10 services healthy. No accuracy claim follows from these tests. The compatible vision-model pilot and measured outcomes are recorded in [the pilot report](14-LOCAL-EVALUATION-PILOT.md). BYOK, durable invite allowances, campaign spend enforcement and hosted release remain planned in [the provider plan](12-PROVIDER-AND-DEMO-PLAN.md) and [hosting preflight](13-HOSTING-PREFLIGHT.md). M1 is still unapproved and untagged.

## 2026-12-02: supplied examples, full-cut compatibility and provider checkpoint

Located the supplied example package already in local downloads. Preserved all source files and imported five exact first-annotated cuts into ignored private storage with hashes, probes and raw version-specific notes. The selected cuts retain 95 top-level notes plus one reply. All five are calibration data because their notes have been inspected; notes, bibles and cast references never enter inference. The new [dataset protocol](15-FOXELLI-EVALUATION-PROTOCOL.md) preserves subjective/context-dependent feedback and discloses a pending semantic-versus-timed scorer accounting improvement. [M2 pre-audit](milestones/M2.md) records the next quality steps.

One full cut exceeds the old three-minute limit and includes four later notes. Raised the default to 240 seconds, removed the fixed 360-frame truncation, aligned orchestrator duration/frame bounds and exposed the server limit to the studio. Independent review caught the separate orchestrator guard; it was fixed before runtime validation. All five full cuts now complete fixture processing with 1,549 actual evidence frames total, including the last cut's frame at 209.5 seconds. Findings remain explicitly simulated; this proves no AI accuracy.

Validation: 46 unit/contract/decoder tests and 47 subtests passed; eight real API integration tests passed; the studio production build/type check passed. All ten services are healthy. No fresh browser visual inspection was run for the duration label. Failed Qwen2.5 tests are retained, experimental batch settings reverted, and the model unloaded. Live profiles remain disabled.

Mo paused the direct Gemini key route, then explicitly requested reuse of an existing OpenRouter key. It is saved privately in the ignored owner-readable environment and passed a metadata-only authentication check. No video or generation request was sent. The OpenRouter adapter and cumulative $3 campaign control are still unimplemented; key authentication is not model validation or proof of account credit. No cloud deployment, email, milestone approval or tag. Detailed results are in [the pilot report](14-LOCAL-EVALUATION-PILOT.md).

## 🔌 Connections needed

| Item | Why pending | Input needed | Test enabled |
|---|---|---|---|
| Examples | Received privately; five selected version-note pairs | Human classification/adjudication | Real evaluation after model outputs |
| Inference | Local candidates failed; OpenRouter credential authentication passed; live flags disabled | OpenRouter adapter/campaign cap or reliable local runtime | Real model smoke test |
| Hosting | MARKY project verified; application not deployed | HTTPS endpoint, runtime limits and finite release plan | Hosted smoke test |

## 2026-12-02: bounded OpenRouter connection and allowance UX

Mo requested less laptop pressure, reuse of the private OpenRouter connection, an additional spending cap and understandable user errors. Local inference remains disabled after the measured10.6GiB model allocation. Implemented the fixed-route OpenRouter frame adapter, stricter $2 shared lifetime demo allowance ($.20/review, $.12/call), expiry, Decimal/transaction-locked reservations, authenticated allowance API/card, paid-action blocking and safe provider/error messages. The shared provider key’s global limit is unchanged; only the AI gateway receives the credential.

Validation:130 unit/contract checks plus47 subtests; separate real PostgreSQL race/fresh-process persistence test; nine real API tests; studio production/type build; allowance-state and full fixture browser suites. Independent audits cleared error-propagation/cancellation/schema changes. Two owned attempts hit a provider schema-complexity rejection, one response failed validation with its precise substage unrecorded, then the fourth owned clip completed successfully. Full Pydantic bounds remain enforced after the simplified wire schema. Successful reported cost$.0005188; ledger retains$.12 allocated and$.36 held, leaving$1.52. This is live connectivity, not quality benchmarking. [Current contract and manual checks](16-DEMO-ALLOWANCE.md).

M1 is still awaiting explicit manual acceptance; M2 human-adjudicated five-episode evaluation, BYOK/invites and GCP release remain pending. No email, cloud deployment, customer footage upload, other-project shutdown or milestone closure occurred.


## 2026-12-02: prevent accidental fixture-only reviews

Mo's uploaded episode displayed simulated findings because the UI selected the first available profile (fixture). Connected OpenRouter is now the default for new uploads, with another live profile or fixture as fallback. No analysis starts until an explicit click. The sample CTA remains free fixture mode. Completed fixture reviews now offer **Run AI review**, reusing the uploaded asset and creating a separate review with a stable idempotency key and fresh allowance precheck. Original simulated results remain labeled. Added request-version/review-ID guards so a delayed fixture response cannot overwrite the AI review.

Validation: production studio build/type check; full real fixture browser test; allowance browser suite; navigation, evidence and cancellation regressions; fully mocked conversion tests covering no automatic call, same-upload reuse, retry identity, delayed-response isolation, expired allowance, mobile layout and offline fallback. Independent source review found no remaining blocker. All ten services healthy; allowance unchanged at $1.52 ($.12 allocated, $.36 held). No paid calls or customer media transmission during these checks. Character/continuity/visual coverage remains a sampled-frame baseline; audio/lip-sync/story remain unsupported. M1 manual acceptance, the actual five-cut baseline/adjudication and GCP release remain pending.


## 2026-12-02: audio/dialogue slice and Anthropic readiness

Mo confirmed the real review works and authorized continued building. Implemented bounded local silence/clipping candidates, optional isolated CPU tiny transcription, source-aligned transcript evidence/seek UI, transcript-grounded story review through existing cloud calls, and a direct Anthropic adapter with hidden-key setup and common $.12/$2 admission. Eleven local runtime containers now include optional speech; default clones retain ten until enabled. Local vision stays disabled. Anthropic remains disabled awaiting the offered key. Foxelli confirmed December 5 submission and approximately 5–10 videos of 1–2 minutes; this supersedes earlier unknown deadline/provider assumptions.

Validation: 188 unit/contract/decoder checks and 126 subtests, nine actual API checks, production studio builds, and fixture/allowance/conversion/multimodal browser suites passed. Independent reviews cleared grounding/disclosure/cancellation/config fixes. Actual speech caught a PyAV 19 incompatibility; pinned 18.1.1 and tested decoding. Tiny speech peaked at ~272 MiB in owned checks and releases model memory between requests. Two explicit owned paid calls: first evidence-validation failure retained $.12 held, second completed in 8.938 seconds with two transcript segments, audio/story partial coverage, and a reported cost of $.0009679. The successful run also exposed a false character claim on identical white frames; general image-hash comparison guard rejects it on frozen offline replay. No accuracy claim; lip sync and dense temporal checks remain pending. Current allowance is $1.16 ($.36 allocated + $.48 held), no resets/refunds. [Setup, evidence, limitations and manual handoff](17-AUDIO-STORY-ANTHROPIC.md).

M1/M2 remain unclosed and untagged; next quality work is real version-aligned baseline/adjudication and later dense/lip-sync validation, followed by GCP release. No customer footage was sent in these build smoke tests, no emails sent by the agent, and no cloud deployment or other-project shutdown.


## 2026-12-02 — confirmed false comparison and bounded visual checks

Mo reported an accessory-disappearance claim contradicted by both cited frames. Preserved the original prediction and confirmed the error against the source. Added lightweight scene cues, a balanced uniform/cut-pair selector (48 OpenRouter frames, 24 Anthropic), and a separate same-model visual check capped at four candidates/24 images. Deterministic guards require subject/visibility/alternative checks, and omit rejected, uncertain or uncheckable claims. The studio shows sample/check/omission counts and labels an empty result as “No findings retained,” not a quality pass. Fixed a false audio-tail warning caused by sub-millisecond PCM rounding.

The $2 lifetime ceiling and all historical charges remain unchanged. Two-pass reviews now reserve $0.24 up front; the per-review default is $0.24. Cancellation checks precede the second transfer/call. A fenced internal held-result endpoint retains private diagnostic outcomes without settling, refunding, or permitting replay. Independent source audits cleared the identified comparison-category, output-size, diagnostic-retention and failure-handling issues.

Live calibration on the affected exact cut completed in 73.497 seconds: 48/175 images, 43 scene cues, two first-pass candidates, zero retained. The model described plot events as defects; the second pass labelled them supported but also reported different subjects, so deterministic guards withheld both. The old accessory claim did not recur; its exact frozen candidate was not separately live-verified. This is a continuing quality failure, not improved recall or a clean-video result. Both calls reported $0.0025686 total; the full $0.24 stayed allocated. Current ledger: $0.72 allocated + $0.48 held, $0.80 remaining. No further paid retry.

Validation: 238 offline checks and 126 subtests passed; two opt-in PostgreSQL tests passed separately in a disposable database, then it was removed. Nine real fixture/API checks, production builds and browser checks passed. These establish engineering behavior, not perception accuracy. [Implementation, exact result, local setup and manual rubric](18-VISUAL-QUALITY-CORRECTION.md). No GCP deployment or milestone closure. Next quality work is reference-scored model comparison, detail/temporal inspection and separate editorial coaching, with honest unsupported lip-sync coverage.


## 2026-12-02 — diagnosis and Foxelli acceptance alignment

Mo requested diagnosis before further implementation after another zero-findings result. Re-read the complete brief and visually verified its scoring page. Read-only inspection of the newest saved review found 48/175 frames, three generated candidates, three rejected by the separate same-model check, and zero retained; no provider failure or capacity omission. The verification explanations remain model judgments, not human-confirmed dispositions. Actual combined reported API cost was $0.0028727, with the separate $0.24 reservation retained. No paid call was made during this audit.

Added the [acceptance audit](19-FOXELLI-ACCEPTANCE-AUDIT.md): exact official 40/25/15/10/10 weights, all six capability gaps, semantic-versus-timing scorer defect, source-based deliverables and next quality sequence. Corrected stale specification status and clarified that microdrama story coaching is already an additional category and lip sync is core. Three visual Partial labels are configured capability disclosures, not measured scores. Full reference reconciliation, human adjudication and benchmark reporting remain unfinished. No official pass cutoff or aggregate scoring formula is provided by Foxelli.

Validation was limited to source/PDF/runtime-record inspection and documentation links/diff; no runtime change, model rerun, deployment, milestone approval or closure. Next: freeze reference interpretations, correct scoring, and compare candidate versus retained outputs before choosing the next perception change.


## 2026-12-02 — compact allowance and review workspace

Mo requested less page scrolling, a compact top-bar allowance, and a clearer right-hand findings panel. Moved the shared allowance into a native header disclosure retaining remaining/limit/allocated/held/expiry, refresh, and unavailable/exhausted explanations. Added keyboard-accessible Findings/Transcript/Coverage tabs, a viewport-sized desktop player/panel, panel-local scrolling, clearer finding cards and a coverage-linked empty state. Moved detailed scan/omission explanations into Coverage while keeping an always-visible summary. All capability labels remain unchanged. Markers reveal their selected finding; tab changes reset scroll; disclosure closes on Escape/outside click; cross-tab actions preserve focus.

Only the Fravli studio container was rebuilt/recreated. Production Next.js build and TypeScript checks passed. Browser checks cover allowance states/blocked actions, mocked multimodal evidence/transcript seeking, arrow-key tabs, disclosure dismissal, empty results, desktop fit, dark/light themes and 320px overflow. The real fixture browser workflow passed upload, actual media/evidence, seek without autoplay, playback, reload, themes/sidebar, 320/390/768 layouts and deletion of its own test asset. Independent source review found no remaining blockers after marker/scroll/focus fixes. No paid model calls or allowance changes were made by this UI work. No cloud deployment, quality improvement claim or milestone closure.

Manual handoff: refresh an existing local review; confirm the allowance is compact in the top bar and opens its full breakdown; switch between Findings, Transcript and Coverage; click a timeline marker and a transcript segment; verify source seeking and unchanged disclosures; inspect light/dark and narrow layouts. Pass when the player/findings begin near the top, panel details remain reachable, controls do not overflow and no financial or analysis disclosure is lost. Awaiting Mo's visual acceptance.


## 2026-12-02 — episode assessment implementation, scoring cards and live blocker

Mo requested all six missing inspection areas plus clickable criterion/rating cards. Implemented an opt-in episode profile with source-aligned direct audio, up to three one-second8fps sequences, up to eight larger detail frames, a48-image total cap, model-based character/prop observations, and dedicated six-category assessment instructions. Added strict source-grounded provisional1–5 ratings, null unsupported values, rejection-linked rating withholding, public API/evidence projections, accessible score dialogs and Foxelli core/additional provenance. The existing compact allowance and tabbed review panel remain intact. Scorer v2 now partitions semantic matches and their timed subset consistently, with versioned migration.

Validation before final diagnostics:262 offline tests,11 opt-in skips and126 subtests passed; nine real fixture/API checks passed. Studio/backend production images built. Mocked scorecard/multimodal browser suites passed light/dark,320px and1366×768 full workspace fit; screenshots visually inspected. These are engineering checks, not measured video-review quality.

One owned synthetic dialogue clip exercised real extraction and the OpenRouter audio/image route. Extraction completed; HTTP200 output failed strict episode-schema validation, so no findings or ratings were published. The existing log identified only output_schema; the exact violating field was not retained and is unknown. Added safe schema-field/error-code diagnostics for subsequent calls;24 targeted adapter/episode checks passed after that change. This does not establish a live fix. Experimental profile disabled locally after the failure. No paid retry. The full $.44 reservation remains held: $.96 allocated + $.92 held, $.12 remaining under the unchanged $2 lifetime ceiling. Actual provider cost for the failed response is unknown. Both normal $.24 and episode $.44 reviews are now blocked by insufficient allowance.

[Implementation, exact limitations, budget state and manual handoff](20-EPISODE-ASSESSMENT.md). M1 remains built/awaiting acceptance; M2 implementation is incomplete at live validation and human-scored quality; M3 remains preflight only. No emails, cloud deployment, other-project shutdown, milestone tag or approval. Next: manual UI review and offline reference/output adjudication; another live call needs explicitly revised allowance, then schema diagnosis/revalidation before a five-cut calibration comparison.


## December 2 — M2 completion work: engineering and offline evaluation checkpoint

Mo requested completing all agent-side M2 work before approval. Fixed record-level episode response recovery, valid abstentions, private failed-response diagnostics with retained usage, actual decoded-audio boundaries, grounded private tracks and comparison timestamps. Optimized the media-worker Docker layer so source edits do not reinstall FFmpeg. These are engineering corrections; the earlier live failure's exact field remains unknown.

Reconciled all 95 original notes plus one reply, five exact source hashes and every saved candidate/attempt. Historical live outputs cover only two cuts; three have fixture tests only. Nine saved claims have provisional diagnoses (seven source-frame checks, two requiring playback), without human-confirmed precision/recall. Private source material stays ignored. Added an aggregate-only reconciliation command and tests.

Validation: 317 tests and 126 subtests passed; 11 opt-in skips included nine real API tests subsequently run separately (all passed) and two database concurrency tests not rerun. Mocked scorecard browser suite passed. Rebuilt/recreated the five changed Fravli backend services; no other project changed. No generation calls this checkpoint. Read-only failed-generation metadata recovery found actual cost $0.0027173; stored completion unavailable. Historical reservations are unchanged.

**M2 remains open, not ready for approval.** The episode profile is disabled pending a successful owned live validation and frozen five-cut baseline/candidate comparison. The $2 lifetime allowance has $0.12 remaining ($0.96 allocated, $0.92 held). A $6 lifetime testing allowance was requested but remains unapproved/unapplied; the proposed campaign's conservative lifetime maximum is $5.72. No resets, releases, automatic retries, email or GCP deployment. See [validation checkpoint and remaining gates](21-M2-VALIDATION-HANDOFF.md).


December 2 follow-up: Mo explicitly answered **“Authorize $6 total for M2 testing.”** This supersedes the pending budget decision above. Applied local lifetime and daily caps of $6, preserving $1.88 historical reservations and the $.44 per-review limit. Enabled the episode profile for one controlled owned validation; stop paid calls if it fails, without automatic retry. The five-cut baseline/candidate comparison follows only if that gate passes. This is not milestone approval.


## December 2 — authorized M2 comparison finished; quality gate failed

Mo authorized $6 lifetime total. The owned 15-second dialogue validation passed, then all five exact cuts were attempted on both frozen profiles at commit d36e32e, without notes in inference or automatic retries. Baseline: five partial results, one false model finding and 11 unresolved local-signal warnings. Episode candidate: four partial results, one provider failure, two false/nonactionable model findings. Assistant review identified no defensible retained-output match to the 95 original notes; all source notes/reply and failed-run dispositions remain private and intact. There is no human-confirmed precision/recall, held-out estimate or official aggregate grade. [Full measured results](22-M2-LIVE-RESULTS.md).

Actual known charge lower bounds were $.0123654 baseline and $.0202175 candidate, with one unknown full charge in each. Wall totals were 589.647s and 801.119s. Lifetime ledger is $4.12 allocated + $1.60 held = $5.72, leaving $.28. No reservations were released, shared-key settings changed, or further paid calls made. Existing failures were preserved.

Postbenchmark changes add structured visual state-transition checks, finding-aligned provisional ratings, explicit context/detail/temporal scope, clearer evidence instructions and 403 errors, bounded private raw/error diagnostics with safe cached projection, and accurate image-count UI. These changes do not rewrite frozen results and have not undergone a new live quality comparison. Independent implementation audits found no remaining code-level blocker; perceptual quality is still inadequate.

Validation:342 tests+126subtests passed;11opt-in skips included9realAPI tests subsequently run separately (all passed in9.68s) and2DBconcurrency checks not rerun. Production backend/studio builds passed; all11services healthy, current source hashes verified in the five rebuilt backends. Updated mocked scorecard browser tests passed. A real saved candidate review loaded in an isolated authenticated browser; source frame decoding/seek, criterion dialog/Foxelli attribution and coverage breakdown passed with no page errors. No new model call was needed. Private comparison HTML browser checks passed for all five local videos, both profile tabs, keyboard navigation, paused evidence seeking, failed-run visibility and 375px layout, with no external requests.

**M2 remains open and is not ready for approval.** M1 is unaccepted; M3/GCP remains undeployed. Next: review the preserved evidence, preflight a controlled alternative-provider experiment when Foxelli's offered key arrives, and stay within the remaining allowance or obtain an explicitly bounded increase before further live testing. The existing Anthropic adapter is frame/transcript-only, not direct-audio parity. No email, cloud deployment, other-project shutdown or milestone tag.


## December 2 — bounded follow-up completed; M2 stays open

Mo confirmed a cap increase and reported $3.48 provider balance. Allocated at most $3 of new app reservations, preserving $5.72 historical usage, for a lifetime/daily cap of $8.72. Six fresh attempts completed: owned and one-cut Lite episode, same-cut Lite frames, owned Haiku frames, and two-cut Haiku frames. Reported charges total $0.1175278; $2.56 remains reserved. Ledger: $6.68 allocated + $1.60 held = $8.28, leaving $.44. No refunds, automatic retries or shared-account changes.

Fixed the audio-plus-transcript citation rejection while retaining direct-audio/time/evidence guards; withheld rating checks now use neutral wording. Implemented an allowlisted startup-selected Haiku route through the existing OpenRouter key, with metadata/price/modality checks and $.48 two-pass reservation. Restored Lite/episode after the experiment to preserve the existing workflow. All new code is in `9397ed4`; client sources/audits remain ignored.

Neither fresh frame model generated AI findings on the matched cut; exact 48-frame hashes/times and transcript matched. Haiku also returned none on a second cut. The reference notes include editorial/temporal feedback excluded by the frame prompt or unsupported by sparse evidence; no quality improvement is claimed. The audio candidate's truth remains unresolved; structural acceptance is not source validation. All 95 original notes remain primary, with no human-confirmed metrics.

Validation:403 tests plus 126 subtests,9 real API checks, independent route audit, fresh catalog preflight and source-hash matches in five rebuilt backends. All 11 services healthy. No new frontend code; no GCP deployment, email, milestone approval or tag. M2 remains open; next implementation hypothesis is a distinct subjective editorial/sequence review, measured separately from technical defects. [Full follow-up and current configuration](23-M2-PROVIDER-COMPARISON.md).


## December 3 — increase allowance for user reviews

Mo requested an increase after the dashboard reached $0 available ($6.68 allocated + $2.04 held). Applied a modest $10 lifetime and daily cap, selected by the operator in response to that request; the $.44 per-review bound is unchanged. Existing reservations remain intact, giving $1.28 of new review allowance. This changes Fravli’s local allowance only, not the OpenRouter wallet or shared key limits. No paid review was started, no held amount was released and no milestone was approved. Only the Fravli orchestrator needed recreation.


## December 3 — additional review headroom

Mo requested a further increase. Raised the local lifetime and daily allowance from $10 to $15, selecting a bounded $5 increment. The $.44 per-review limit, existing allocated usage and held reservations remain unchanged. No provider-wallet top-up, shared-key change, paid generation or milestone approval. Only the Fravli orchestrator was recreated.


## December 3 — assessment citation-loss correction

Mo reported four core scorecards unassessed in an episode review. Private raw-response inspection showed four category records rejected solely because their citation lists exceeded the eight-item schema limit (10/18/18/34 references). Lip sync independently abstained; Audio returned a provisional 5/5. Three visual suggestions were omitted separately: one unknown evidence reference, two failed visual consistency/alternative checks.

Raised the assessment citation limit to 128 while retaining every citation and all grounding, modality and score-alignment guards; 129 remains invalid. Policy `findings-aligned-ratings-v4`. Offline replay recovers provisional character/continuity 5/5; visual/story remain withheld for unsupported deductions, lip sync remains unassessed, Audio 5/5 unchanged. This is structural recovery, not accuracy validation. Original review/audit unchanged; no paid call, cap change, reservation release or milestone approval.

Validation:410 tests plus 126 subtests; 11 opt-in skips. Independent source review found no blocker. [Exact diagnosis and limits](24-ASSESSMENT-CITATION-FIX.md).


## December 5 — hosted demo deployed; provider funding blocks AI readiness

Mo requested urgent deployment for the submission. Deployed source `07ff82d` to the isolated `fravli-demo` VM in `marky-513121` (`us-east1-b`), with trusted HTTPS at https://fravli-35-231-138-104.sslip.io, a private shared demo login, immutable AMD64 image identities, and 11 healthy services. Existing MARKY resources were preserved. Native sequential builds ran on the new VM, avoiding local emulation/model load. The [release record](26-HOSTED-RELEASE.md) documents the deliberate registry-plan exception, cost and expiry.

Six release-configuration tests, independent configuration review, nine external API checks and the real-browser fixture workflow passed. Desktop/mobile screenshots were inspected; upload, source/evidence playback, seeking, session isolation, cancellation/deletion and readable failure handling were checked. Initial database/media backup restored successfully in isolation, including matching database counts and all 279 media-file hashes; restart preserved the existing review, playback, session and allowance.

The sole hosted two-minute owned-clip AI test reached inference but failed with OpenRouter's insufficient-credit response. Read-only provider metadata confirmed no usable account balance. No retry or release of its $.44 hold occurred. Paid profiles are paused; free fixture mode is usable. The hosted allowance is $4.96 remaining of $5.40. Historical local reservations remain $9.60 with local paid inference disabled, preserving the authorized aggregate $15 ceiling. A funded provider connection and a successful bounded live smoke are required before AI submission readiness.

M2 remains open and failed its recorded quality gate; deployment is not accuracy approval. M3 is deployed with engineering checks, but live-inference acceptance and Mo's manual approval remain open. No email was sent and no approval tag was created. The VM automatically stops December 13 at 00:00 UTC; retained disk/IP remain billable. Estimated running cost is $1.90/day before traffic/model costs, with GCP credits unverified.


## December 5 — submit without further paid AI testing

Mo selected Foxelli’s offered Anthropic connection, then confirmed that no key has arrived and explicitly instructed proceeding without another paid AI test or further personal AI spending. Submission now proceeds with the verified hosted fixture, source and local setup, and the disclosed incomplete AI validation/quality results. Do not top up OpenRouter, prompt for a key now, enable live inference or schedule another paid test. Both hosted and local paid inference remain disabled; caps and existing holds remain unchanged. Future activation requires Foxelli’s key and agreed spending authorization/validation. The direct Anthropic adapter is frame/transcript-only. No email was sent; the submission draft was updated. This is a submission-scope decision, not M2/M3 approval.


## December 5 — session Anthropic connection build

Mo requested browser key entry for Foxelli and correction of the misleading $4.96 demo label. Implemented an explicitly consented, session-private, eight-hour memory-only Anthropic connection; saving never calls the provider. Immutable job binding and fenced owner resolution prevent cross-session use or fallback after revoke/replace/restart. Operator-funded inference remains disabled; existing budget reservations stay intact. The UI distinguishes the spending limit from unknown provider credit and labels saved keys as live-test pending. No new paid test is authorized.

Independent review cleared the change after fixing fallback and malformed-JSON edge cases. 434 tests plus 126 subtests passed (two opt-in database skips), six release configuration checks and both app typechecks passed. Mocked browser lifecycle checked consent, clearing, no key retention, error redaction, no automatic review, and 320/390/768 layouts. Native AMD64 deployment and actual hosted connection/fixture checks follow. [Contract](27-SESSION-ANTHROPIC.md). M2/M3 approval unchanged.


## December 6 — session key entry deployed and checked

Deployed source d380f42 to the existing Fravli VM; immutable 13-image AMD64 lock and 11 healthy running services verified, with credential-module hash parity in five backends. Preserved previous release and fresh pre-update database/media/config backup; no migration or ledger reset. Actual hosted key API and browser lifecycle passed using deliberately fake keys, all removed afterward; no provider request or paid AI test. Nine hosted API regression checks passed46.53s and real fixture browser workflow passed. Desktop and settled mobile screenshots inspected. Cap5.40/allocated0/held.44/remaining4.96 unchanged. Operator routes disabled, sessionAnthropictrue and pricepinDec5 verified; expiresDec13UTC. README/submission/privacy/connectionrunbook updated with limitations and unsent email. Funded Anthropic end-to-end review still pending; M2quality/M3manualapproval unchanged.


## December 6 — submission email sent by Mo

Mo confirmed sending Lina the demo and repository links, private access details, December 12 availability, and the disclosed provider-testing and analysis-quality limitations. Recorded the submission in README and the submission guide without publishing credentials. Await Foxelli’s response and coordinate the first funded Anthropic end-to-end review; no operator-funded test is scheduled. M2 quality remains open and M3 manual approval remains unrecorded. Documentation-only update; no deployment, inference call or allowance change.
