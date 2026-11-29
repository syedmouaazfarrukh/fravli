# Local and GCP operating blueprint

Status: design only. **All app setup, release, migration, smoke and backup commands below are planned contracts. Their files/services do not yet exist.** They must be implemented and verified from a fresh checkout before this becomes a runnable handoff. GCP VM direction is selected; the project will be chosen later.

## Local operation

The README contains the short setup sequence. Support Docker Desktop on macOS/Windows and Docker Engine/Compose v2 on Linux. Publish the gateway on `127.0.0.1:18730`; API debug port `127.0.0.1:18731` is opt-in. Database, orchestrator, workers, AI gateway and media store have no public host ports. Local `/` serves the marketing site; `/studio/new` opens upload; `/studio/*` serves the product; `/api/*` routes to the product API. Studio must build with a matching `/studio` base path, including assets and navigation. Check for collisions before launch; remap this project's ports only.

Initial full-stack sizing hypothesis: 4 CPU cores, 12–16 GB allocated memory and 30 GB free app/media disk for cloud-backed inference. Ten persistent services and FFmpeg may make a smaller memory allocation unsuitable; measure idle and peak usage with one review before naming a minimum. This excludes model weights and is not a measured minimum. Enforce scratch space quotas and refuse new jobs before disk exhaustion. Linux GPU and Apple Silicon inference need separate tested paths; do not imply an NVIDIA Compose profile works on a Mac.

Proposed `.env.example` keys:

```dotenv
FRAVLI_ENV=local
FRAVLI_HTTP_PORT=18730
FRAVLI_DEFAULT_PROFILE=cloud-balanced
FRAVLI_PROFILE_PATH=/app/config/review-profiles.local.yaml
FRAVLI_STORAGE_BACKEND=filesystem
FRAVLI_MEDIA_STORE_URL=http://media-store:8080
FRAVLI_STORAGE_ROOT=/data/media
FRAVLI_ORCHESTRATOR_URL=http://orchestrator:8080
FRAVLI_AI_GATEWAY_URL=http://ai-gateway:8080
FRAVLI_STUDIO_BASE_PATH=/studio
FRAVLI_REVIEW_BUDGET_USD=2.00
FRAVLI_MAX_ACTIVE_JOBS=1
FRAVLI_MAX_QUEUED_JOBS=10
FRAVLI_UPLOAD_MAX_MB=300
FRAVLI_UPLOAD_MAX_SECONDS=180
FRAVLI_RETENTION_DAYS=7
GEMINI_API_KEY=
POSTGRES_PASSWORD=
FRAVLI_PRODUCT_DB_PASSWORD=
FRAVLI_WORKFLOW_DB_PASSWORD=
# Generate distinct internal service credentials; distribute by audience/role.
# Database URL is composed securely for internal db:5432; never printed.
```

Generate distinct local database and service credentials during setup; never ship a usable production default. `.env` and `config/*.local.yaml` stay ignored. Only the services requiring a secret receive it. A cloud provider key means the relevant footage leaves the laptop even though the web app is local.

### Full-stack startup contract — planned, not runnable yet

The named services, configuration files and scripts must be created in M1. The gateway is the only normal host entry point. Do not start a second project on these ports if occupied.

```bash
cp .env.example .env
cp config/review-profiles.example.yaml config/review-profiles.local.yaml
# Generate credentials and configure an operator-approved model profile.
docker compose -p fravli up -d --build db media-store
docker compose -p fravli exec -T db pg_isready -U fravli
docker compose -p fravli run --rm migrate
docker compose -p fravli up -d --build orchestrator ai-gateway media-worker review-worker api marketing studio gateway
docker compose -p fravli ps
curl --fail http://localhost:18730/api/health/ready
```

Open `http://localhost:18730` for marketing and `http://localhost:18730/studio/new` for upload. Test the release build of both Next.js containers, not only their development servers. Production fixtures must be conspicuously labelled; a hosted submission defaults to live review.

The migration service must declare a healthy-database dependency and retry authenticated connections within a bounded timeout. The proposed readiness command uses the planned bootstrap role `fravli`; its result must succeed before migrations proceed. `pg_isready` checks server acceptance, while migration preflight verifies actual credentials. Studio's `/studio` prefix is fixed at build time, not a runtime-only environment switch. Preserve it through gateway routing and test static/image assets. [Next.js basePath](https://nextjs.org/docs/app/api-reference/config/next-config-js/basePath)

```bash
# Planned diagnostics and scoped shutdown.
docker compose -p fravli logs --tail=100 api orchestrator media-worker review-worker ai-gateway media-store
docker compose -p fravli stop
```

Normal stop retains volumes. Destructive `down -v` is not an ordinary shutdown instruction. Logs must redact credentials and confidential media content. Resource limits, restart policies and health checks belong to each service; startup ordering alone does not replace retries/readiness. A worker liveness probe confirms its loop/process; its readiness includes recent authenticated orchestrator contact and decoder/model capability state as applicable, without paid inference.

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
| Job stalled | Outbox delivery, orchestrator availability, stage lease/fence, worker heartbeat, disk and provider timeout logs |
| Marketing loads, studio fails | Gateway path routing, Next.js base path and static asset paths |
| Playback fails on seeking | API authorization and store Range / 206 / 416 behavior |
| Player seek differs | Proxy/source timestamp mapping and browser codec path |
| No findings | Inspect coverage and stage failures; never assume clean video |

M1 local acceptance: clean clone -> setup -> migrate -> healthy gateway -> marketing CTA -> studio upload -> live baseline review -> selected note seeks correctly -> refresh retains job -> stop only `fravli`. Independently restart media-worker, review-worker and orchestrator mid-job; prove checkpoint recovery, stale-write rejection and no duplicate publication. Restart API while an outbox command is pending; prove it is delivered after recovery. Test media-store interruption, provider timeout with uncertain charge, budget exhaustion and tombstoned deletion. Fixture and live tests must be separately labelled. Marketing failure should not remove `/studio` or `/api` routes; test independent service health.

## GCP deployment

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
| GCP project | Mo will choose later | Project/region/billing and permissions | Provisioning and hosted smoke test |
| Domain | Not purchased | Domain/subdomain and DNS control | HTTPS |
| Provider key/budget | No live setup | Approved live configuration | Full hosted review |
| Retention/access | Proposed | Operator decision | Session isolation and deletion/restore checks |
