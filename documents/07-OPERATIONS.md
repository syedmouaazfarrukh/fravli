# Local and GCP operating blueprint

> Session Anthropic configuration: [key entry, expiry, billing and validation](27-SESSION-ANTHROPIC.md). The single AI gateway keeps keys only in memory; restarting it requires reviewers to reconnect. Never run multiple gateway replicas without replacing this credential design.

> December 5 hosted demo: use the [actual release record](26-HOSTED-RELEASE.md) and [submission guide](25-SUBMISSION.md) for the deployed configuration. The sections below retain the original operations design where it differs.

> December 2 implementation update: the operator-managed OpenRouter adapter, $2 lifetime allowance and user-facing error states are implemented. Use [the current allowance runbook](16-DEMO-ALLOWANCE.md). BYOK and invite quotas below remain planned; older key/campaign-control gaps and Gemini-only setup instructions are historical.


Historical blueprint status: M1 local runtime implemented. The December 5 GCP deployment and initial backup/restore are now verified in the release record above; hosted AI validation remains incomplete. Use the exact current [README startup commands](../README.md#run-locally) and [M1 evidence/manual script](milestones/M1.md). The remaining GCP sections are planned contracts, not executable deployment claims.

## Local operation

Use [First live review](11-FIRST-LIVE-REVIEW.md) for hidden-prompt Gemini key storage, a metadata-only account check, proposed pilot budgets and an exact live smoke-test rubric. This setup path does not change the container architecture or enable inference automatically.

Ten persistent containers run under Compose project `fravli`. Only Caddy publishes `127.0.0.1:18730`. Marketing uses `/`, studio `/studio/*` (Next.js build-time base path), and the API `/api/*`. Database, media and internal workflow/model endpoints have no published host port. Workers hold no database passwords; only the media-store mounts the durable media volume. Separate product/workflow roles own their schemas. Provider secrets are confined to the AI gateway.

Run `python3 scripts/setup.py` once to create distinct credentials in ignored `.env` with mode 0600. It never overwrites existing settings. `.env.example` is the actual supported configuration reference; the earlier proposed profile YAML is not implemented. If changing the port, update `APP_ORIGIN` too. Changing database passwords after initialization requires an explicit credential rotation, not merely editing `.env`.

Fixture mode requires no model or key. All M1 reviews are partial; fixture findings are simulated and live sampled-frame findings remain unverified. Gemini accepts up to 24 selected JPEGs, Ollama up to eight. Neither adapter currently performs native video/audio analysis. To enable a live profile, deliberately set the live/provider flags, model/endpoint and provider key if applicable, then run `docker compose -p fravli up -d --force-recreate api ai-gateway orchestrator`. Never publish `.env` or print interpolated Compose configuration into a public log.

For native Ollama on Docker Desktop, the default endpoint is `http://host.docker.internal:11434`; Compose also supplies the Linux host-gateway mapping. Download an image-capable model separately and size its hardware independently. Hosted local inference means a model server reachable from the chosen VM, not the reviewer's laptop. Live modality, outbound privacy and billing checks remain pending.

Local limits: 300 MB upload, 240 seconds, 25 active assets per session, one upload slot, one active review and ten queued; a review deadline is 15 minutes. CPU, memory and scratch-space limits are declared in Compose. The decoder validates actual media after upload. Budget reservations are conservative operator estimates, not a proven invoice cap. Ambiguous provider calls are not automatically repeated; usage and unknown costs remain explicit.

Seven-day retention currently deletes original/derived media through durable cleanup. PostgreSQL issue/metadata and tombstone records remain. Clearing a browser cookie loses guest access; accounts are future work. Asset deletion revokes new reads immediately and retries storage cleanup. Cancellation prevents new model admission and stale publication but cannot undo an already dispatched provider request. Orphan collection, metadata purge and backup retention remain planned.

```bash
docker compose -p fravli ps
docker compose -p fravli logs --tail=100 api orchestrator media-worker review-worker ai-gateway media-store
docker stats --no-stream
docker compose -p fravli stop
```

Normal stop retains volumes; `down -v` is destructive and is not a normal shutdown step. HTTP container probes check process liveness; API readiness checks its database. Worker liveness checks the running loop. These probes are not proof of end-to-end readiness or model availability: perform the sample review and inspect stage progress. Logs must exclude provider keys, cookies and media contents.

| Symptom | Check / remedy |
|---|---|
| Port occupied | Remap Fravli port and Origin only |
| Write rejected | Use the exact `APP_ORIGIN`; local deployments also accept `localhost`/`127.0.0.1` aliases at the configured scheme/port; retain session cookie and CSRF token |
| Profile unavailable | Enable deliberate server configuration; separately verify model capability/access |
| Upload rejected or review failed | Size, decoder/container/duration limits and stage error |
| Job stalled | Outboxes, workflow leases, worker loop, storage/disk and deadline |
| Studio assets fail | Preserve `/studio` prefix through Caddy and Next.js build |
| Playback/seek fails | API ownership, prepared proxy, Range/206/416 and source-time mapping |
| No findings | Read coverage and failures; do not infer a flawless video |

The local milestone records actual integration/recovery/browser evidence separately from live inference and release acceptance. A fresh checkout still needs the initial image/dependency downloads; no host app dependencies are required. A clean release on Linux/AMD64, hosted abuse controls, backups/restoration and live model cost tests are gates for M3.

## GCP deployment

2026-11-30: Mo selected the existing MARKY GCP project. Read [the measured hosting preflight](13-HOSTING-PREFLIGHT.md) before provisioning: billing is enabled, but remaining credit and eligibility are not visible to the current account. Existing MARKY resources must remain separate.

### Selected initial topology

```mermaid
flowchart TB
    U[Foxelli browser] --> G
    subgraph VM[Dedicated GCP VM: Compose fravli]
        G[Caddy gateway] --> M[Marketing]
        G --> S[Studio]
        G --> A[Product API]
        A --> O[Orchestrator]
        A --> D[(PostgreSQL product schema)]
        O --> W[(PostgreSQL workflow schema)]
        MW[Media worker] --> O
        RW[Review worker] --> O
        RW --> AI[AI gateway]
        AI --> O
        A --> MS[Private media store]
        MW --> MS
        RW --> MS
        MS --> PD[(Persistent media volume)]
        AI --> MS
    end
    AI --> P[Configured cloud or private local model]
    AR[Artifact Registry image digests] --> VM
    SM[Secret Manager] --> VM
    VM --> BK[Private consistent backups]
```

The two schema symbols are **one PostgreSQL container**, not two servers. On-demand migrations/evaluation and optional local inference are omitted from this deployment overview; see the [complete service inventory](02-ARCHITECTURE.md#boundaries-and-containers).


Propose a CPU VM starting at 4 vCPU / 16 GB RAM with a 50–100 GB data disk, then right-size after measuring the ten-service graph, sample decoding and one concurrent review. Consider 2 vCPU / 8 GB only after actual peak-memory and latency evidence supports it. This is a sizing hypothesis, not a cost promise or a request to provision now. Use an EU region if the selected project and media-processing requirements permit; hosting region alone does not guarantee model-processing residency.

Use a dedicated service account with only repository-read, required secret-version access and backup/object permissions for named resources. Application services do not need project Editor/Owner. Use metadata-based credentials on the VM, not downloaded service-account keys. [Secret Manager guidance](https://docs.cloud.google.com/secret-manager/docs/best-practices)

The VM startup path should install/run Docker Compose through an auditable startup/systemd configuration on a supported OS. Avoid the deprecated Compute Engine container-startup-agent path. [Compute Engine containers](https://docs.cloud.google.com/compute/docs/containers)

### Release procedure to implement

1. Choose project/billing owner, region/zone, domain, VM resources and monthly infrastructure budget. Confirm provider data settings and review spend limits.
2. Provision the VM, data disk, Artifact Registry repository, restricted service account, secret versions, backup bucket and narrowly targeted firewall rules. Expose 80/443; keep database/API/model ports internal. Use IAP or restricted operator SSH access.
3. CI tests and builds one immutable image per application service for `linux/amd64` off the demo VM. Locally test ARM64 builds on Apple Silicon; also run a release smoke on the AMD64 target. Multi-platform manifests can share the Git SHA, but record the selected platform digest; they are not byte-identical images across CPU architectures. Tag with the Git SHA, record immutable image digests, scan dependencies and test the built backend import. The exact AMD64 images validated for release are the images pulled on GCP; do not rebuild after acceptance. Never ship secrets in build args or image layers. [Artifact Registry](https://docs.cloud.google.com/artifact-registry/docs/docker/pushing-and-pulling)
4. Pull a release manifest containing code SHA, image digests, migration version, model/profile hash and public configuration. Render root-restricted runtime secrets from Secret Manager without logging them.
5. Back up current database/media metadata if upgrading. Pause job admission, drain or checkpoint work, run the explicit migration service, then start the candidate release with health checks.
6. Point DNS to the selected host and verify Caddy HTTPS. Use same-origin `/api` routing so frontend assets do not contain environment-specific API URLs.
7. Run the real hosted smoke test from an external browser. Confirm live profile, upload, completed/partial state, real evidence, seek accuracy, refresh recovery and correct private media access.
8. Record release evidence and the actual URL in README/PROGRESS. Do not claim deployment success from container startup alone.

Proposed deployment host commands once the release files exist:

```bash
# Run in the chosen release directory; provision and secrets are separate steps.
docker compose -p fravli -f compose.gcp.yaml pull
docker compose -p fravli -f compose.gcp.yaml up -d db media-store
docker compose -p fravli -f compose.gcp.yaml exec -T db pg_isready -U fravli
docker compose -p fravli -f compose.gcp.yaml run --rm migrate
docker compose -p fravli -f compose.gcp.yaml up -d
docker compose -p fravli -f compose.gcp.yaml ps
```

These omit resource-creation commands deliberately until actual project/domain values are chosen. Production Compose is standalone and pinned to released images. Do not build source on the small demo host or use mutable `latest` tags. Docker supports environment-specific production configuration; adapt service settings explicitly. [Docker production guide](https://docs.docker.com/compose/how-tos/production/)

### Foxelli's hosted workflow

Provide the actual HTTPS URL and any agreed demo access code privately. Their browser receives an anonymous session; no account registration or cloud/API credentials are required. The public marketing CTA opens the studio; account signup is a later creator-product option and must not block this review flow. Provider/profile selection is limited to approved server configurations. Show upload constraints, progress, issue list and coverage limitations. A test episode must be private to that browser session unless a deliberate scoped sharing feature is later approved.

### Backups, rollback and operations

Back up PostgreSQL and the media/evidence manifest to a private bucket with an explicit retention policy. Record the database checkpoint, freeze deletion/garbage collection and copy every immutable object referenced by that checkpoint through a backup-only credential, then verify every manifest object exists. A database dump alone does not back up videos. Test restoring a consistent checkpoint into an isolated instance before calling the backup reliable.

Rollback selects the previous immutable image/profile manifest. Use compatible expand/contract migrations; a backward-incompatible migration needs its documented restore/recovery procedure, not blindly starting old code. Preserve in-flight job data and stop new admissions during recovery. Document recovery-point/recovery-time targets after measuring restore time; none are promised yet.

Structured logs carry cross-service trace ID, job/stage IDs, lease fence, attempt, model, duration and normalized error codes. Forward the same trace ID through gateway, API, orchestrator, workers and provider calls. A failed marketing container must be distinguishable from analysis unavailability. Health summaries should report each responsibility without exposing private configuration. Track queue age, heartbeat, failed/partial jobs, input/storage size, provider usage and daily spend. Alert on disk pressure, failed backups and repeated inference failures. Never log full videos, transcripts, provider keys or signed URLs.

Seven-day retention is proposed, not final. Align primary media expiry, backups and provider-file deletion policies. Logs should keep operational metadata without long-lived confidential content. Budget alerts are not hard spending caps; enforce call/job admission in the application and configure provider/project quotas where supported.

Infrastructure cost includes VM hours, disk, snapshots/backups, Artifact Registry, network egress, external IPv4, logs and inference. Do not reuse an old claim that a static VM IPv4 address is free: current network pricing charges applicable external addresses. Build a dated project/region-specific estimate before provisioning. [GCP network pricing](https://cloud.google.com/vpc/network-pricing)

### Future Cloud Run option

Move the media-store backend to private GCS and metadata to Cloud SQL. Keep marketing/studio/API distinct services and preserve the AI gateway contract. API creates a durable request/outbox record; orchestrator dispatches stage jobs through a Cloud Run Jobs adapter with the review/stage ID. Reconciliation retries missed dispatches; database claims/fencing make duplicate job launches safe. A Cloud Run service must not start untracked background work after returning a response. [Service timeouts](https://docs.cloud.google.com/run/docs/configuring/request-timeout), [Cloud Run Jobs](https://docs.cloud.google.com/run/docs/create-jobs)

Use scoped expiring signed/resumable upload paths for large media. Authorize upload completion, validate object metadata and byte limits, and keep bucket IAM private. Signed URLs are bearer access: avoid logs/referrers and minimize lifetime. Configure Range playback and explicit CORS where needed. [GCS signed URLs](https://docs.cloud.google.com/storage/docs/access-control/signed-urls)

This is a future architecture decision, not part of the first VM delivery. Migration is justified by measured concurrent demand, operational needs or availability requirements.

## 🔌 Connections needed

| Item | Why pending | Input | Verification |
|---|---|---|---|
| GCP region/lifetime | Project selected; credit details inaccessible but visibility waived | Region/lifetime and dated resource estimate | Provisioning and hosted smoke test |
| Domain | Not purchased | Domain/subdomain and DNS control | HTTPS |
| Provider key/budget | No live setup | Approved live configuration | Full hosted review |
| Retention/access | Proposed | Operator decision | Session isolation and deletion/restore checks |
