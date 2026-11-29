# Local and GCP operating blueprint

Status: design only. **All app setup, release, migration, smoke and backup commands below are planned contracts. Their files/services do not yet exist.** They must be implemented and verified from a fresh checkout before this becomes a runnable handoff. GCP VM direction is selected; the project will be chosen later.

## Local operation

The README contains the short setup sequence. Support Docker Desktop on macOS/Windows and Docker Engine/Compose v2 on Linux. Publish the gateway on `127.0.0.1:18730`; API debug port `127.0.0.1:18731` is opt-in. PostgreSQL and worker have no public host ports. Check for collisions before launch; remap this project's ports only.

Initial sizing hypothesis: 4 CPU cores, 8 GB allocated memory and 20 GB free app/media disk for cloud-backed inference. This excludes model weights and is not a measured minimum. Enforce scratch space quotas and refuse new jobs before disk exhaustion. Linux GPU and Apple Silicon inference need separate tested paths; do not imply an NVIDIA Compose profile works on a Mac.

Proposed `.env.example` keys:

```dotenv
FRAVLI_ENV=local
FRAVLI_HTTP_PORT=18730
FRAVLI_DEFAULT_PROFILE=cloud-balanced
FRAVLI_PROFILE_PATH=/app/config/review-profiles.local.yaml
FRAVLI_STORAGE_BACKEND=filesystem
FRAVLI_STORAGE_ROOT=/data/media
FRAVLI_REVIEW_BUDGET_USD=2.00
FRAVLI_MAX_ACTIVE_JOBS=1
FRAVLI_MAX_QUEUED_JOBS=10
FRAVLI_UPLOAD_MAX_MB=300
FRAVLI_UPLOAD_MAX_SECONDS=180
FRAVLI_RETENTION_DAYS=7
GEMINI_API_KEY=
POSTGRES_PASSWORD=
# Database URL is composed securely for internal db:5432; never printed.
```

Generate a local database password during setup; never ship a usable production default. `.env` and `config/*.local.yaml` stay ignored. Only the services requiring a secret receive it. A cloud provider key means the relevant footage leaves the laptop even though the web app is local.

### Three runtime modes

| Mode | What it proves | Requirements |
|---|---|---|
| Fixture demo | Installation, UI flow and seeking | Docker; conspicuous fixture badge; no accuracy claims |
| Local app + cloud model | Full pipeline with hosted inference | Provider account/key and budget |
| Local app + local inference | Privacy/offline behavior for supported modalities | Downloaded weights, adequate hardware, configured local endpoint |

For native Ollama on Docker Desktop, use `http://host.docker.internal:11434` as an operator-only endpoint. On Linux, explicitly map `host.docker.internal` to `host-gateway`, or use an internal model service. Keep the model server off public interfaces. A GCP-hosted container cannot reach the reviewer's laptop through `localhost` or `host.docker.internal`; hosted local inference means a server in the deployment's private network.

Offline operation must fail visibly if a stage needs external inference or a missing downloaded model. Verify with outbound networking disabled. Provide a coverage label for local frame-only mode until transcription/audiovisual methods exist.

### Troubleshooting and acceptance

| Symptom | Check / expected remedy |
|---|---|
| Port occupied | Inspect listener and remap Fravli only |
| Model unavailable | Verify configured ID, provider permissions and modality preflight |
| Local model connection refused | Check host/container route and private server binding |
| Upload rejected | Display actual size/duration/codec limit; inspect decoder result |
| Job stalled | Worker heartbeat, lease expiry, disk and provider timeout logs |
| Player seek differs | Proxy/source timestamp mapping and browser codec path |
| No findings | Inspect coverage and stage failures; never assume clean video |

M1 local acceptance: clean clone -> setup -> migrate -> healthy gateway -> fresh upload -> live baseline review -> selected note seeks correctly -> refresh retains job -> restart worker recovers -> stop only `fravli`. Fixture and live tests must be separately labelled.

## GCP deployment

### Selected initial topology

```mermaid
flowchart TB
    R[Foxelli browser] --> T[Domain and HTTPS]
    subgraph VM[Dedicated Compute Engine VM]
        T --> C[Caddy 80 and 443]
        C --> W[Next.js]
        C --> A[FastAPI]
        A --> DB[(PostgreSQL)]
        J[Python worker] --> DB
        A --> PD[(Persistent media disk)]
        J --> PD
    end
    AR[Artifact Registry] --> VM
    SM[Secret Manager] --> VM
    J --> AI[Configured AI provider]
    VM --> BK[Private backup bucket]
```

Propose a CPU VM starting at 4 vCPU / 8 GB RAM with a 50–100 GB data disk, then right-size after measuring sample decoding and one concurrent review. This is a sizing hypothesis, not a cost promise or a request to provision now. Use an EU region if the selected project and media-processing requirements permit; hosting region alone does not guarantee model-processing residency.

Use a dedicated service account with only repository-read, required secret-version access and backup/object permissions for named resources. Application services do not need project Editor/Owner. Use metadata-based credentials on the VM, not downloaded service-account keys. [Secret Manager guidance](https://docs.cloud.google.com/secret-manager/docs/best-practices)

The VM startup path should install/run Docker Compose through an auditable startup/systemd configuration on a supported OS. Avoid the deprecated Compute Engine container-startup-agent path. [Compute Engine containers](https://docs.cloud.google.com/compute/docs/containers)

### Release procedure to implement

1. Choose project/billing owner, region/zone, domain, VM resources and monthly infrastructure budget. Confirm provider data settings and review spend limits.
2. Provision the VM, data disk, Artifact Registry repository, restricted service account, secret versions, backup bucket and narrowly targeted firewall rules. Expose 80/443; keep database/API/model ports internal. Use IAP or restricted operator SSH access.
3. CI tests and builds AMD64 images off the demo VM. Tag with the Git SHA, record immutable image digests, scan dependencies and test the built backend import. Never ship secrets in build args or image layers. [Artifact Registry](https://docs.cloud.google.com/artifact-registry/docs/docker/pushing-and-pulling)
4. Pull a release manifest containing code SHA, image digests, migration version, model/profile hash and public configuration. Render root-restricted runtime secrets from Secret Manager without logging them.
5. Back up current database/media metadata if upgrading. Pause job admission, drain or checkpoint work, run the explicit migration service, then start the candidate release with health checks.
6. Point DNS to the selected host and verify Caddy HTTPS. Use same-origin `/api` routing so frontend assets do not contain environment-specific API URLs.
7. Run the real hosted smoke test from an external browser. Confirm live profile, upload, completed/partial state, real evidence, seek accuracy, refresh recovery and correct private media access.
8. Record release evidence and the actual URL in README/PROGRESS. Do not claim deployment success from container startup alone.

Proposed deployment host commands once the release files exist:

```bash
# Run in the chosen release directory; provision and secrets are separate steps.
docker compose -p fravli -f compose.gcp.yaml pull
docker compose -p fravli -f compose.gcp.yaml run --rm migrate
docker compose -p fravli -f compose.gcp.yaml up -d
docker compose -p fravli -f compose.gcp.yaml ps
```

These omit resource-creation commands deliberately until actual project/domain values are chosen. Production Compose is standalone and pinned to released images. Do not build source on the small demo host or use mutable `latest` tags. Docker supports environment-specific production configuration; adapt service settings explicitly. [Docker production guide](https://docs.docker.com/compose/how-tos/production/)

### Foxelli's hosted workflow

Provide the actual HTTPS URL and any agreed demo access code privately. Their browser receives an anonymous session; no account registration or cloud/API credentials are required. Provider/profile selection is limited to approved server configurations. Show upload constraints, progress, issue list and coverage limitations. A test episode must be private to that browser session unless a deliberate scoped sharing feature is later approved.

### Backups, rollback and operations

Back up PostgreSQL and the media/evidence manifest to a private bucket with an explicit retention policy. Copy immutable referenced media while preventing garbage collection, then verify every manifest object exists. A database dump alone does not back up videos. Test restoring a consistent checkpoint into an isolated instance before calling the backup reliable.

Rollback selects the previous immutable image/profile manifest. Use compatible expand/contract migrations; a backward-incompatible migration needs its documented restore/recovery procedure, not blindly starting old code. Preserve in-flight job data and stop new admissions during recovery. Document recovery-point/recovery-time targets after measuring restore time; none are promised yet.

Structured logs carry job/stage IDs, attempt, model, duration and normalized error codes. Track queue age, heartbeat, failed/partial jobs, input/storage size, provider usage and daily spend. Alert on disk pressure, failed backups and repeated inference failures. Never log full videos, transcripts, provider keys or signed URLs.

Seven-day retention is proposed, not final. Align primary media expiry, backups and provider-file deletion policies. Logs should keep operational metadata without long-lived confidential content. Budget alerts are not hard spending caps; enforce call/job admission in the application and configure provider/project quotas where supported.

Infrastructure cost includes VM hours, disk, snapshots/backups, Artifact Registry, network egress, external IPv4, logs and inference. Do not reuse an old claim that a static VM IPv4 address is free: current network pricing charges applicable external addresses. Build a dated project/region-specific estimate before provisioning. [GCP network pricing](https://cloud.google.com/vpc/network-pricing)

### Future Cloud Run option

Move media to private GCS and metadata to Cloud SQL. API creates a durable job/outbox record; a dispatcher launches Cloud Run Jobs with the job ID. Reconciliation retries missed dispatches; database claims/fencing make duplicate job launches safe. A Cloud Run service must not start untracked background work after returning a response. [Service timeouts](https://docs.cloud.google.com/run/docs/configuring/request-timeout), [Cloud Run Jobs](https://docs.cloud.google.com/run/docs/create-jobs)

Use scoped expiring signed/resumable upload paths for large media. Authorize upload completion, validate object metadata and byte limits, and keep bucket IAM private. Signed URLs are bearer access: avoid logs/referrers and minimize lifetime. Configure Range playback and explicit CORS where needed. [GCS signed URLs](https://docs.cloud.google.com/storage/docs/access-control/signed-urls)

This is a future architecture decision, not part of the first VM delivery. Migration is justified by measured concurrent demand, operational needs or availability requirements.

## 🔌 Connections needed

| Item | Why pending | Input | Verification |
|---|---|---|---|
| GCP project | Mo will choose later | Project/region/billing and permissions | Provisioning and hosted smoke test |
| Domain | Not purchased | Domain/subdomain and DNS control | HTTPS |
| Provider key/budget | No live setup | Approved live configuration | Full hosted review |
| Retention/access | Proposed | Operator decision | Session isolation and deletion/restore checks |
