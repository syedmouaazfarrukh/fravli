# Hosted demo preflight

Checked 2026-11-30. Mo selected the existing MARKY Google Cloud project for Fravli and authorized setup using available free credit. Mo authorized setup, and later waived waiting for billing-account visibility. This does not establish a credit balance or a successful release. Exact resource/account identifiers and read-only audit results are in ignored `data/cloud-audit/2026-11-30.json`.

## What is verified

- The selected project exists, is active, has billing enabled, and Mo's current Google account has project Owner.
- It already hosts two ready MARKY Cloud Run services, a running Cloud SQL database, and a stopped outreach VM with a retained 50 GB balanced disk. Those resources belong to existing work and were not changed. Their usage can consume shared credit; a stopped VM does not imply its disk is free.
- The linked billing account denies the current account access to its details. Project Owner does not establish billing-account visibility. The remaining credit, expiry, trial/upgrade dates and eligible SKUs are **unknown**.
- The Billing Budget API is disabled in the selected project. No API, billing plan, IAM policy, budget or cloud resource was changed during this audit.
- Browser access could not supply the missing billing information: the desktop integration requires an app update/network-policy fix. A billing owner must provide the credit details or grant appropriate billing visibility before the free-credit claim can be verified.

## Free credit and model billing are separate

Google's current free-trial documentation excludes Gemini API in AI Studio from Welcome-credit use. It also excludes Gemini platform/Vertex AI for trial signup **or paid upgrade on/after November 16, 2026**. An earlier project creation date is not proof of earlier trial signup/upgrade or model eligibility. Do not activate a paid upgrade as a speculative credit workaround. [Free-trial terms](https://docs.cloud.google.com/free/docs/free-cloud-features)

Gemini Developer API can have its own free tier or paid/prepaid billing. OpenRouter has separate provider billing. Neither a ChatGPT subscription nor a Claude subscription should be represented as an API key or bundled API budget. Use explicit API credentials and validate actual account access. [Gemini billing](https://aistudio.google.com/docs/billing), [OpenRouter BYOK](https://openrouter.ai/docs/guides/overview/auth/byok)

The always-free Compute Engine offer is an `e2-micro` within specific regional/usage limits, not an arbitrary ten-container host. Do not deploy the existing decoder/database workload onto it without resource evidence. The selected dedicated VM should be described as **credit-funded if eligible**, not permanently free. [Compute Engine free tier](https://cloud.google.com/products/compute)

An attached public IPv4 address is billable; the current standard-VM rate is $0.005/hour. Storage, backups, network egress and image storage can also cost money. The older workspace deployment note saying attached IPs are free is outdated and must not drive this release estimate. [Network pricing](https://cloud.google.com/vpc/network-pricing), [Disk pricing](https://cloud.google.com/compute/disks-image-pricing)

## Concrete release direction

Preserve the existing ten-service Compose topology and create dedicated `fravli-*` resources in the selected project. Do not reuse or restart the outreach VM, share MARKY's application database, copy its provider credentials, or alter its Cloud Run services. Keep PostgreSQL inside the Fravli deployment for this small demo; another managed database is unnecessary.

Size from actual decoding/one-review peak memory, including OS overhead. The earlier 4 vCPU/16 GB proposal is a conservative hypothesis; test a smaller 2 vCPU/8 GB configuration before choosing it. Build AMD64 images off the demo host, pin immutable digests and keep cloud secrets separate from local `.env`.

Mo explicitly waived waiting for billing-account visibility. Continue preparation with credit balance and expiry marked unknown; do not promise free hosting. Before provisioning, select a region and finite demo lifetime, and calculate VM + disk + IPv4 + backup/egress + registry cost from that region's current quote. Record projected gross cost and credit coverage as unverified unless billing evidence arrives. Cloud budget alerts are notifications; application admission limits and a deliberate shutdown date serve different purposes. No credit balance or hosting estimate is invented in this document.

Public hosting requires HTTPS, private assets, upload/queue limits, durable invite allowances and provider spending controls. BYOK needs the credential and lifetime-budget boundaries in [the provider plan](12-PROVIDER-AND-DEMO-PLAN.md). A browser cookie alone is not a reliable three-review allowance because users can clear it. Use three sponsored reviews per invite initially, with an explicit operator extension to five; allow reviewers to supply their own key after that, subject to media/runtime limits.

The release acceptance test is an external upload → real review → evidence → seek flow, followed by cross-session denial, quota exhaustion, cancellation, restart, backup/restore and rollback checks. A running VM is not a production-ready claim. Publish the actual HTTPS link only after those pass.

## Deliverables for Foxelli

1. A tested hosted HTTPS link and private invite allowance.
2. Public repository with the existing local Docker setup and provider configuration instructions; local hosting may use a cloud model or a separately installed local vision model.
3. A one-page approach/accuracy report distinguishing synthetic checks, independent draft annotations, supplied strategist notes and unseen validation. Public substitute films cannot establish Foxelli's requested reference recall.

The current repository has local setup and a fixture/live-adapter foundation. Hosted release files, BYOK storage/UI, invite quotas and cloud acceptance remain implementation work. The [operations guide](07-OPERATIONS.md) is the full release contract; do not run its clearly marked planned commands as if their files exist.

## 🔌 Connections needed

| Input | Enables |
|---|---|
| Billing-account credit balance, expiry and eligible services | Verifiable credit-funded hosting plan |
| Hosted domain/subdomain and finite demo lifetime | HTTPS release and infrastructure cost estimate |
| Sponsored API key or verified eligible provider access | Hosted inference under a separately allocated sponsor budget; the $3 total applies only to the five-video experiment |
| Gmail connection | Latest Foxelli thread, deadline and attachment check |
