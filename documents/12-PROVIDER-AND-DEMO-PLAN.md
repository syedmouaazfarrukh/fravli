# Provider connections and bounded demo plan

> December 5 update: the narrow session-private Anthropic connection is being implemented under [the current contract](27-SESSION-ANTHROPIC.md). Broader multi-provider BYOK, persistent credentials and user accounts below remain planned.

> December 2 implementation update: the operator-managed OpenRouter adapter, $2 lifetime allowance and user-facing error states are implemented. Use [the current allowance runbook](16-DEMO-ALLOWANCE.md). BYOK and invite quotas below remain planned; older key/campaign-control gaps and Gemini-only setup instructions are historical.


Research/design checkpoint: **2026-11-30**. This is a proposed implementation contract, not a description of deployed features. Source inspected at `a46d8d4`; the tracked working tree was clean before this document. No credentials were read or copied, inference requested, or cloud resources changed for this research.

## Recommendation and decisions

Mo requested a public GCP link plus reproducible local setup, user-supplied provider keys, three to five sponsored reviews, and a roughly $3 limit. He also requested five micro-drama samples and comparison against independently prepared notes. Investigate the GCP project associated with MARKY; its name alone does not establish billing ownership, remaining credits, or eligibility.

Build **OpenRouter BYOK first**, alongside the existing direct Gemini and local Ollama paths. An OpenRouter key can select allowlisted image-capable models from Google, Anthropic and OpenAI without three simultaneous adapter projects. It is an OpenRouter account key; it does not accept a user's direct Anthropic or OpenAI key interchangeably. Add direct OpenAI and Anthropic adapters next when those connections are needed. Keep the selected provider, model and billing owner visible before review.

Mo confirmed **$3 total for all five videos**: this is the aggregate experiment lifetime ceiling, including retries, verification and prompt-tuning calls. It is not $3 per video, per visitor, per day, or permission for an uncapped hosting bill. Start the hosted entitlement at three reviews per issued invite, expandable to five by the operator after measured cost. The five-video development run and visitor demo are separate pools; they must not each silently receive a new $3 allocation. Proposed allocation for a five-video baseline is at most $0.40 admitted per video, leaving $1 for limited verification/tuning. This allocation is a planning ceiling, not a measured price or assurance five reviews fit. If a validated upper bound cannot fit, stop admission and report the reason.

Use the current 240-second/300 MB defaults as maximums for the proposed initial demo, then offer duration bands with a displayed reservation derived from selected frames, resolution and output limits. Duration alone is not token cost. A shorter clip may permit five reviews within an entitlement; extending three to five still requires an explicit operator quota change and remaining campaign funds. Trimming a long sample creates a separately hashed excerpt with original-to-excerpt timestamp mapping, not a claim to have reviewed the full story.

## What actually exists

| Area | Inspected implementation | Required change |
|---|---|---|
| Providers | `ai_gateway.py` has fixture, Gemini Developer API and Ollama adapters | OpenRouter adapter, session credentials and endpoint-specific capability registry |
| Input | At most 24 Gemini or eight Ollama sampled JPEGs; 10 MB evidence batch | Explicit image budget per profile; paired/crop/temporal quality work remains M2 |
| Result | Three visual categories; `baseline_unverified`; server validates timestamps and evidence IDs | Preserve this contract; unsupported audio/lip-sync stays unsupported |
| Credentials | Operator Gemini key in private environment, AI gateway only | User-managed encrypted credential records and lifecycle endpoints |
| Identity | Seven-day guest cookie; no account/invite entitlement | Non-resettable sponsored entitlement independent of a new cookie |
| Budget | Orchestrator reservations, daily advisory lock, per-review sum, no automatic retry of uncertain calls | Campaign lifetime and invite limits, explicit call caps, decimal arithmetic and policy snapshots |
| Accounting | Gemini raw token metadata; actual dollar cost unknown; reservation retained after settlement | Provider-reported cost separately from estimates/reservations, reconcile unknown outcomes |
| Configuration | Global environment profile flags; API profile availability is not an account check | Owner-aware profiles, key metadata preflight and actual live smoke evidence |
| Hosting | Local ten-container Compose; no hosted deployment verified by this document | GCP project/billing verification, immutable AMD64 release, TLS, access and restore checks |

Existing `MODEL_CALL_RESERVATION_USD=2` would admit only one call under a $3 total cap. Lowering that variable arbitrarily does not lower the provider's bill. Current daily reservations reset their admission window each day and therefore cannot enforce a lifetime $3 experiment cap. Gemini's 4,096 output-token limit alone does not bound every input or reasoning charge. These gaps must be resolved before claiming a hard sponsored allowance.

## Provider boundary

Keep adapters inside the existing `ai-gateway` container. Do not add one container per vendor. Introduce a common request containing a server-selected profile version, review/stage/fence identity, bounded evidence references, schema/prompt version, credential reference and billing scope. Workers carry only an opaque credential reference, never a provider key.

Each adapter implements `capabilities`, metadata-only `check_connection`, `estimate_upper_bound`, `analyze` and normalized `usage`. A capability record includes images/native video/audio, structured-output support, maximum image count/bytes, supported resolutions and token limits, retention/routing settings, pricing source/date and validation status. Reject unsupported modalities before sending. No text-only fallback, automatic premium upgrade, unbounded model picker, browser-supplied endpoint or cloud fallback from a local profile.

For OpenRouter, start with non-streaming Chat Completions, inline JPEG data URLs, a pinned model and JSON-schema response format. Validate locally even when the provider supports structured outputs. Allowlist the upstream provider and disable fallback; require compatible parameters, disallow provider data collection, and select zero-retention endpoints only where support and the user's requirements permit. Fail closed when no compliant route exists. Model catalog entries are discovery evidence, not proof of access or quality. The documented image-input and schema features are endpoint/model dependent. [Image inputs](https://openrouter.ai/docs/guides/overview/multimodal/image-understanding), [structured outputs](https://openrouter.ai/docs/guides/features/structured-outputs), [provider routing](https://openrouter.ai/docs/guides/routing/provider-selection).

Normalize provider request/generation ID, requested and returned model, upstream route, input/output/reasoning/cache usage, cost currency/source, latency, bounded evidence count and prompt/profile hashes. Parse monetary values using decimal arithmetic. OpenRouter documents response `usage.cost`; preserve a reported zero, treat missing cost as unknown, and retain upstream cost separately when supplied. Do not double-count upstream cost and OpenRouter cost. A billed but invalid model response still contributes to cost. [Usage accounting](https://openrouter.ai/docs/cookbook/administration/usage-accounting).

## User keys, expiry and deletion

The studio offers **Sponsored demo**, **Use my API key**, and **Local model** only when their profiles are available. A key is entered in a masked field, sent once over the same-origin authenticated API, and immediately cleared from component state after submission. Never use localStorage, URLs, analytics, logs, browser-readable cookies or `NEXT_PUBLIC_*` for keys. The API forwards it transiently over the authenticated internal channel to the AI gateway; HTTP transport logs and error bodies must redact it. Return only provider, connection ID, safe last-four label, expiry and validation state.

Add a `credentials` schema with a dedicated AI-gateway database role, isolated from `product` and `workflow`. This adds schema ownership, not another persistent container. The AI gateway alone persists/decrypts keys. Store AES-256-GCM ciphertext, fresh random nonce, key version and expiry; authenticated additional data binds credential ID, owner session ID and provider. Require a stable configured master key in every environment that enables BYOK; no ephemeral fallback. Hosted key material comes from the chosen secret-management arrangement and stays separate from DB backups. Encryption at rest does not hide keys from the server operator or provider; state that plainly in the UI.

Default credential lifetime: **24 hours or session expiry, whichever is sooner**. Expose delete-now and replace controls. On deletion/expiry, block future use immediately and cancel queued work using that reference. Already dispatched requests cannot reliably be recalled or refunded. The gateway rechecks ownership, expiry, revocation, live job identity and current lease immediately before reservation/dispatch. Owner identity comes from authenticated session/job records, never a browser-supplied owner ID. Rotation creates a new immutable credential version; a queued job must not silently switch to a new key.

Scheduled cleanup deletes expired ciphertext; session deletion revokes associated credentials. Document backup retention and restore-time expiry filtering: deleting a row is not a claim that old backups were instantly erased. Never return plaintext through any credential endpoint. Proposed external routes: `POST /api/connections`, `GET /api/connections`, `POST /api/connections/{id}/check`, `DELETE /api/connections/{id}`. Every write retains current CSRF/exact-origin checks and owner isolation. Connection checks make metadata requests only; display that this does not prove generation works.

MARKY's inspected `auth/encryption.py`, `auth/api_keys.py` and `llm/openrouter_client.py` provide useful AES-GCM, owned-key and provider-cost patterns. Adapt the concepts, not its source wholesale: its per-process development master-key fallback, absent authenticated owner metadata and admin environment-key fallback do not meet this contract. No MARKY secrets, users or database records are needed.

## Sponsored access and spend enforcement

Use operator-issued, high-entropy invite codes with server-side hashes and expiry. Redeeming one binds an entitlement to the guest session; it does not create more credit. Store quota against the durable invite ID, so clearing cookies, repeating redemption or copying a link cannot reset it. A copied invite may share its fixed allowance; it is not verified personal identity. Provide controlled operator rebind/reissue for a lost cookie. Do not send invites automatically. A private code permits the no-signup Foxelli experience without turning every anonymous visitor into a sponsored spender.

The orchestrator owns invite/campaign entitlement and admission records in `workflow`. The API validates the guest and forwards redemption to it through authenticated RPC. Job registration atomically claims an entitlement slot and enqueues work under a unique job ID; outbox replay is idempotent. Reject exhausted requests before decoding or inference. Add per-session/invite upload byte/storage limits and server-wide disk/queue gates so rejected paid jobs cannot be used to fill storage. IP rate limits may supplement these rules but cannot replace entitlement identity.

Before each provider dispatch, one database transaction locks campaign, entitlement and review counters in a consistent order, verifies current lease/cancellation/credential binding, and checks:

1. Review count allowance and one active review per invite.
2. Lifetime campaign, invite, per-review and UTC daily dollar limits.
3. Maximum calls per review/campaign, input bytes/frames and output/reasoning limits.
4. A valid, pinned price/capability snapshot and available estimated upper bound.

Record the reservation and a unique logical call ID before dispatch. A crash or timeout after possible dispatch leaves the reservation held; retries must not create a new paid call. A duplicate completion or outbox message cannot increment counters twice. Settlement stores actual usage/cost independently and never replaces an unknown charge with zero. For the first pilot, retain conservative reservations for the whole campaign rather than recycling apparent savings. Reconcile uncertain calls before operator-approved retry; make cancellation/refund semantics visible.

Use a dedicated provider key/account spending limit as a second control where available, rather than sharing an unrestricted general-purpose key. OpenRouter supports managed keys with limits; a management key is privileged and must not be accepted as a generation key or exposed to the application browser. Provider limits, app reservations and invoice charges are different concepts. Cloud Billing alerts are notifications, not real-time hard stops. [OpenRouter key management](https://openrouter.ai/docs/guides/overview/auth/management-api-keys), [Cloud budgets](https://docs.cloud.google.com/billing/docs/how-to/budgets).

BYOK charges the user's chosen provider account, uses its own reservation/call ledger, and never falls back to the sponsor key after an error. CPU, storage, upload and concurrency limits still apply. Tell users the maximum configured reservation before starting and that invoice totals can differ if the provider's metering or pricing changes. Do not market “unlimited with your own key.”

## GCP credits are not an inference wallet

As checked on 2026-11-30, Google documents $300 Welcome credit for eligible new accounts, normally valid for 90 days. Remaining amount, expiry and eligible services must be read from the actual billing account. Credit is not newly awarded for each project. The current Free Trial page excludes Gemini API in AI Studio; it also excludes Gemini platform/Vertex AI for trial signups or paid upgrades on or after **2026-11-16**, and excludes managed partner-model APIs. Do not upgrade an account assuming Vertex is a credit workaround. [Official Free Trial restrictions](https://docs.cloud.google.com/free/docs/free-cloud-features).

The Gemini Developer API and a GCP Vertex/Gemini-platform endpoint have different authentication, billing eligibility and region/configuration contracts. An AI Studio key does not establish a Vertex credit route. The Developer API billing guide separately explains Welcome-credit exclusion and limited grandfathering. A free API tier may have different data-use terms and quotas; it is not an appropriate default for confidential Foxelli footage without checking applicable terms and authorization. [Gemini API billing](https://aistudio.google.com/docs/billing), [Gemini API terms](https://aistudio.google.com/terms).

OpenRouter is a separate bill: do not assume GCP credits pay it. Recommend using any verified eligible GCP credits for VM/disk/network/registry costs, while choosing the inference route on explicit account eligibility and measured costs. A VM hosting ten containers should not be promised as always-free merely because a small free-tier VM exists. Size from peak decoding tests and bound retained media. The cloud audit established project ownership, linked billing and existing resources. Credit grant/expiry and eligible SKUs remain unverified; Mo explicitly waived waiting for billing visibility. Track gross costs without assuming credit coverage. Do not repurpose or start the old MARKY VM automatically.

The parallel read-only audit identified the selected MARKY project with the current Gmail as project owner and billing enabled, but billing-account detail access was denied. Existing Cloud Run services, a running Cloud SQL instance and a stopped VM/disk mean other resources may already consume funds. Exact credit balance, expiry and eligible SKUs remain unknown. Project ownership is not billing-account visibility. Use the separate hosting preflight for its dated evidence; no infrastructure changes are implied here.

## Evaluation and implementation sequence

The received Foxelli package now supplies the primary development corpus. Use the five exact first-annotated cuts and the [dataset-specific protocol](15-FOXELLI-EVALUATION-PROTOCOL.md). All five are calibration data because their notes have been inspected; no untouched holdout claim applies. Keep notes, series bibles and cast references outside core inference. The earlier substitute films remain secondary research copies with unverified public reuse rights, not licensed demo assets.

The local pilot has not passed: the installed Qwen3 and Qwen2.5 candidates failed bounded owned-clip checks. Live profiles are disabled. After pausing the direct Gemini key route, Mo requested reuse of an existing OpenRouter credential. It is now stored privately and passed the metadata-only authentication check; no generation request or video upload occurred. This does not implement the OpenRouter adapter or lifetime campaign control. Validate a reliable runtime on the owned synthetic clip before running the selected supplied cuts. Preserve M1’s unapproved status and all failed attempts.

For the hosted/paid path, the recommended implementation order is:

1. Finish the current local/manual checkpoint; preserve M1's unapproved status until Mo explicitly accepts it.
2. Add the adapter interface, OpenRouter metadata check and offline contract tests. Confirm actual model access and pricing before any paid test.
3. Add encrypted connection lifecycle, invite entitlements and lifetime budget/call accounting. Run race/recovery tests before enabling sponsored access.
4. Run one owned or licensed clip, inspect provider-reported cost and evidence. Admit the remaining corpus only within the same experiment ceiling.
5. Evaluate baseline, make one targeted prompt/evidence change, and report raw counts, misses, false positives, time error, coverage and full cost. More calls require remaining reserved headroom.
6. Prepare the immutable AMD64 deployment, then live fresh-browser upload/playback/evidence smoke test and backup/restore test. Publish the actual tested link and local setup instructions together.

No method can establish lip-sync from the current sparse stills. A multi-provider switch alone does not implement shot comparisons, crops, dense motion checks or independent verification; those remain explicit quality work.

## Acceptance tests and documentation updates

| Contract | Required verification |
|---|---|
| Provider portability | Same normalized schema/evidence validation across fixture, Gemini, Ollama and OpenRouter; unsupported model refused before call |
| Key isolation | Two owners cannot list/use/delete each other's key; ciphertext/nonce/owner/provider tampering fails; no plaintext in DB/logs/errors/browser persistence |
| Lifecycle | Restart preserves valid encryption; delete, expiry, replacement and session expiry block queued dispatch; restore does not revive expired keys |
| No sponsored fallback | Invalid/empty BYOK returns actionable failure with zero sponsor calls |
| Invite quota | Concurrent requests, multiple cookies and outbox replay cannot exceed one durable invite's allowance |
| Budget safety | Decimal boundary cases, different reviews racing the last cents, day rollover under lifetime cap, duplicate settle, dispatch crash, stale fence and ambiguous timeout |
| Accounting | Reported zero, absent/invalid cost, sub-cent values, failed-but-billed responses and provider-vs-estimate labels preserved |
| Hosted operations | Exact HTTPS origin, secure cookie, protected internal ports, fresh session ownership, bounded disk, cancellation and tested restore/rollback |
| Evaluations | Frozen hashes/profile/prompts, no reference labels in requests, one-to-one human-adjudicated matches, failure denominators and retained holdout history |

Implementation must update README; `02-ARCHITECTURE.md` for credential schema/boundaries; `03-TECH-STACK.md` for tested model/pricing; `06-EVALUATION.md` for corpus/run evidence; `07-OPERATIONS.md` for keys/invites/backup/limits; `11-FIRST-LIVE-REVIEW.md` for actual selected provider and budget; `DECISIONS.md`, `PROGRESS.md` and milestone handoffs. Update Compose secrets/network/roles, migrations, `services/README.md`, API schemas and tests with the runtime changes. Replace stale “project chosen later” language only after the cloud audit identifies the destination. Re-render the visual PDF after the architecture is settled, keeping design pictures distinct from runtime evidence.

## 🔌 Connections needed

| Input | Why needed | Test enabled |
|---|---|---|
| Optional credit details | Project/billing are verified; balance/expiry are unknown and Mo waived waiting | Confirm credit coverage, independent of release preparation |
| Dedicated provider key or user's BYOK | Existing adapters have no live validation | Metadata access and bounded real inference |
| Hosted demo allocation | The accepted $3 five-video experiment does not fund a new allowance per guest; hosting is separate | Invite/campaign admission and limited hosted pilot |
| Human adjudication; sample reuse permission if publishing | Private research corpus is ready; public reuse rights are unverified | Confirmed references and lawful public demo assets |
| Foxelli episodes/strategist notes | Still absent at this design checkpoint | Task-specific recall/precision benchmark |
