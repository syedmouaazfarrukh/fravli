# Architecture decision register

Updated 2026-12-02. Only explicit user choices are marked accepted. Implementation and validation statuses remain separate.

| ID | Decision | Status | Reason / next evidence |
|---|---|---|---|
| D00 | Product name Fravli; repository `syedmouaazfarrukh/fravli` | Accepted by Mo; repo connected | Existing project decision |
| D01 | Dedicated GCP VM for initial demo in the selected MARKY project | Accepted by Mo; project verified 2026-11-30, not provisioned | Billing enabled; credit balance/expiry unverified. Mo waived waiting for billing visibility; region/sizing/lifetime still to resolve |
| D02 | Paid Gemini 3.8 Flash first; optional 3.1 Pro Preview verification experiment | Recommended; not connected | Current documented modalities; compare on real annotated data |
| D03 | $3 aggregate API ceiling for the five-video campaign, including retries/verification | Accepted by Mo; lifetime enforcement not implemented | Supersedes the original $30 experiment proposal; daily/per-call caps are insufficient |
| D04 | Explicit staged pipeline, paired comparisons, crops and verification | Proposed | Ablate each addition against reproduced baseline |
| D05 | Anonymous session access, seven-day media retention; optional shared demo gate | Proposed | Confirm reviewer workflow and deletion/backup policies |
| D06 | Orchestrator-owned PostgreSQL leased stages; private filesystem-backed media-store; one active review | Proposed | Restart, stale-writer and storage-pressure tests |
| D07 | Cloud Run/GCS/Cloud SQL migration only after a demonstrated need | Proposed future direction | Concurrent demand/operations evidence |
| D08 | Episode issue report separate from reviewer benchmark; no universal quality score | Recommended | Gold annotation matching and optional future rubric |
| D09 | Ship one cloud profile, then one local image profile with explicit coverage | Proposed | Modality tests and hardware benchmark |
| D11 | Separate container responsibilities; marketing separate from studio; Docker Desktop then GCP | Direction accepted by Mo, 2026-11-29; exact ten-service contract proposed | Test network contracts, independent restarts, resource use and private storage |
| D12 | Light-first studio, dark setting, collapsible sidebar, video/timeline and right inspector; new logo | Direction accepted by Mo; visual assets are concepts | Review interaction and brand direction; verify accessibility in code |
| D13 | Creator accounts/library/coaching after Foxelli slice; AI editing later | Features requested by Mo; phasing recommended | Preserve submission scope, then define identity migration and human rubric |
| D14 | Master, product, marketing and review agents following milestone rhythm | Team direction requested by Mo; work partition proposed | Concrete file ownership, reviewer independence and manual handoff evidence |
| D10 | Research/design skill remains separate from app runtime and deployment | Implemented as a reusable documentation skill | Skill validation, update checklist and source provenance |

The original single-worker layout is superseded by D11. D06 retains leased jobs and filesystem storage but moves ownership behind explicit service APIs. This is a design revision, not a deployed migration.

## M1 implementation checkpoint — 2026-11-29

Mo explicitly authorized implementation after the container/visual blueprint. Ten containers, the four-role team, original vector branding and the guest review studio are built. This records authorization to build, not approval to close M1. The manual handoff remains the next gate.

Implementation choices pending that review: seven-day guest/media lifetime, sampled-image Gemini/Ollama baseline, explicit fixture default, $2 review/$10 daily conservative admission reservations (live disabled), shared Python package with separate service entry points, and the private single-process media store. The $30 experiment proposal is not an active spend authorization. Native video/audio, paired/crop/dense checks, independent verification, hosted access/backup controls and measured provider preflight remain later work. No model accuracy or billing evidence exists yet.

## 2026-11-30: evaluation and hosted-demo direction

Mo authorized a five-video comparison with **$3 total across all five**, including retries and verification. This supersedes the earlier proposed $30 experiment allowance for this campaign. It does not authorize $3 per video, invite, day or provider. Paid providers remain disabled until a validated campaign-wide admission control and key are available. The current daily/per-call controls alone do not implement a lifetime campaign cap.

Five private substitute AI short films were acquired with provenance; they are not Foxelli examples and lack a verified public redistribution license. Three development clips and two unseen clips are separated. Assistant-authored provisional references are frozen before model outputs; these are not strategist gold. Local Qwen3-VL 2B via Ollama is the initial no-provider-fee experiment, with sampled-image coverage only. No automatic cloud fallback.

Mo requested OpenRouter/major-provider BYOK and a small sponsored allowance. The concrete proposed credential, invite and spend boundaries are in [the provider plan](12-PROVIDER-AND-DEMO-PLAN.md); these features are not yet implemented. [Hosting preflight](13-HOSTING-PREFLIGHT.md) records verified access and unknown billing facts.

## 2026-12-02: supplied examples available

Located the example package already downloaded locally. Raw media, notes, series bibles and cast references remain private. Evaluate notes only against their named cut; a latest cut can have no notes or contain fixes. All five supplied episodes are development/calibration data because note snippets have been inspected during preparation. The production baseline receives video-derived evidence only, not strategist notes, bibles or cast references. See [the dataset-specific protocol](15-FOXELLI-EVALUATION-PROTOCOL.md). Substitute clips remain secondary research evidence. No model accuracy claim or milestone closure follows from ingestion.

## Assumptions to revisit

- Episodes are normally 1–2 minutes, but sample encodings/sizes are unknown; initial upload caps are provisional.
- Foxelli submission needs no account. Mo requested accounts/library for the broader product; AI editing and versioning remain later phases.
- The supplied package contains five multi-version episodes, rather than the three examples described in the brief. Use exact version-note pairs as development/calibration data; no claim that these are untouched holdouts.
- Provider support, price and model availability are checked documentation evidence, not proof of access in Mo's account.
- The original PDF states three days; the email's precise deadline remains unconfirmed because its attachment-message date was omitted.
- The first VM is a single point of failure; backups/recovery are required, but high availability is not promised.

## Change procedure

Append the decision's outcome and evidence when accepted. Update linked docs using the checklist in [the plan](04-IMPLEMENTATION-PLAN.md). Do not reclassify proposed choices as accepted merely because code was written. Record superseded decisions instead of silently erasing their rationale.

## 🔌 Connections needed

| Item | Needed decision/input | Verification |
|---|---|---|
| Final design choices | Model/budget/access/retention acceptance | M0 handoff |
| External dependencies | Samples and GCP project available; reliable inference, human adjudication and HTTPS destination remain | Live accuracy and deployment tests |

## 2026-12-02 — bounded OpenRouter demo

Mo requested reuse of the existing OpenRouter connection, an additional spending limit, clear provider failures and visible demo allowance. Implement a conservative $2 shared lifetime cap below the previously authorized $3 total evaluation ceiling, $.20 per review and $.12 per pinned OpenRouter call. Preserve the shared key’s global settings. Retain all reservations, including uncertain calls, across restarts. Local Ollama remains disabled due to measured memory pressure and repeated smoke failures. This does not close M1 or authorize an accuracy claim. [Implementation and manual acceptance](16-DEMO-ALLOWANCE.md).


## December 2 — next build authorized and Foxelli provider confirmed

Mo reported the real review works and requested continued implementation. User-pasted correspondence confirms Saturday December 5 submission, Anthropic as Foxelli's provider, an offered key and 5–10 videos of 1–2 minutes. Build the audio/dialogue slice and Anthropic connection without enabling an absent credential or lifting the shared $2 cap. Optional tiny CPU speech is isolated and bounded; the failed local vision models remain unloaded. Audio/story stay partial and lip sync unsupported until actual evidence supports stronger coverage. [Build contract and manual handoff](17-AUDIO-STORY-ANTHROPIC.md). This authorizes work, not milestone closure.

## 2026-12-02 — respond to observed review quality failure

Mo reported a false visual comparison and missed issues. Implemented generic scene-aware selection and a bounded same-model second pass, without episode-specific inference rules or reference-note input. The $2 lifetime ceiling is unchanged; the operator per-review default increases from $0.20 to $0.24 to admit two separately bounded $0.12 generations up front. No historical reservation is released. Same-model acceptance remains unverified by a human; milestone approval is pending. See [quality correction](18-VISUAL-QUALITY-CORRECTION.md).


## December 2 — diagnose coverage and align acceptance before more tuning

Mo explicitly requested the reasons for Partial/Unsupported coverage and alignment with Foxelli's scoring and completion criteria. The [acceptance audit](19-FOXELLI-ACCEPTANCE-AUDIT.md) records the source rubric and current implementation gaps. Preserve all original strategist feedback in primary reporting; objective-only evaluation is secondary. Separate semantic matches from timecode performance, job completion from modality coverage, and actual API usage from reserved allowance. Do not invent Foxelli's overall grading formula or pass threshold. Next-work ordering is a recommendation, not completed implementation or milestone approval.


## December 2 — six-category assessment and scoring cards

Mo requested implementation of the six analysis gaps and clickable scores explaining each criterion and Foxelli provenance. Implement bounded direct audio, detail/dense frames and model-based within-episode comparisons in an opt-in `openrouter-episode` profile. The 1–5 rubric is our provisional implementation choice, not a Foxelli grade or accepted human calibration. Keep unsupported/unassessed values null; preserve partial coverage and no aggregate pass/fail. Correct reviewer-evaluation matching separately with scorer v2.

The full-context audio bound requires $.32 plus a $.12 visual recheck, admitted as $.44 up front under the unchanged $2 lifetime cap. One owned smoke failed strict output validation and retained its reservation. Disable the experimental profile until repaired/live-validated; $.12 remains and no retry is authorized by implementation alone. Added safe field/code diagnostics without claiming a known root cause. [Contract, results and manual checks](20-EPISODE-ASSESSMENT.md). No milestone closure or GCP release.


## December 2 — M2 completion authorization does not change the spending cap

Mo requested all agent-side M2 work before milestone approval. Continue engineering, offline diagnosis and evaluation preparation autonomously. Preserve the explicit $2 lifetime cap and all held reservations. A separate $6 lifetime allowance request is pending, not accepted; it would cover one owned validation and five baseline/candidate pairs with a $5.72 maximum including prior reservations. Stop on failed owned validation before corpus runs; no automatic retry. Keep the experimental episode profile disabled until validated. Neither assistant-only note interpretations nor passing software tests establish video-review accuracy. [Checkpoint and remaining approval gates](21-M2-VALIDATION-HANDOFF.md).


December 2 follow-up: Mo explicitly answered **“Authorize $6 total for M2 testing.”** This supersedes the pending budget decision above. Applied local lifetime and daily caps of $6, preserving $1.88 historical reservations and the $.44 per-review limit. Enabled the episode profile for one controlled owned validation; stop paid calls if it fails, without automatic retry. The five-cut baseline/candidate comparison follows only if that gate passes. This is not milestone approval.


## December 2 — preserve failed comparison, do not approve M2

The $6 authorized campaign completed after a passing owned integration smoke. Both profiles failed to demonstrate useful source-note coverage; candidate retained narrative false positives and one review failed. Preserve all95 notes, unknown charges and reservations. Keep M2 open, publish only anonymous aggregate findings and software evidence, and retain source/report/session data privately. Postbenchmark prompt/consistency changes require a separate live validation before claiming improvement. Do not spend the remaining $.28 on an automatic retry or silently increase the cap. A controlled alternative-provider comparison is the next recommendation; Foxelli's offered Anthropic key is still absent, and its implemented adapter supports frames/transcript only. [Results and remaining gates](22-M2-LIVE-RESULTS.md).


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
