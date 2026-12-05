# December 5 hosted release

The HTTPS demo is deployed. Operator-funded AI inference is paused because the configured provider account has no usable credit. The later session Anthropic extension lets reviewers enter their own key in Settings; funded-provider validation is pending. Initial recovery checks passed. This record separates deployment evidence from the still-open M2 accuracy work.

| Resource | Value |
|---|---|
| Project / VM / zone | `marky-513121` / `fravli-demo` / `us-east1-b` |
| Host | `fravli-35-231-138-104.sslip.io` (temporary DNS, reserved IP) |
| Compute / disk | `e2-standard-2`, 2 vCPU / 8 GiB; 50 GiB balanced persistent boot disk |
| Network | Dedicated `fravli-demo` VPC; `fravli-demo-us-east1` subnet; public TCP 80/443, SSH only through IAP |
| VM credentials | No service account or OAuth scopes; fresh application secrets outside source/images |
| Current source release | `d380f423a898e7db777895aef0f500d3c2768a03` (session Anthropic extension) |
| Runtime release | `/opt/fravli/releases/d380f42/compose.gcp.yaml`; immutable image lock beside it |
| Private configuration | `/opt/fravli/runtime.env`, mode 0600; never print resolved Compose configuration |
| Persistence | Compose project `fravli`; separate database, media, speech-model and Caddy volumes |
| Demo end | Application expiry and VM auto-stop: December 13, 2026 at 00:00 UTC |

Existing MARKY resources were not reused or modified. The demo has no GPU and no local vision model. The isolated CPU speech service uses the small pinned transcription model. The first release is built sequentially on the empty AMD64 VM, then frozen by every service's immutable image ID. This is the documented small-demo exception to the earlier off-host registry proposal; future deployments must preserve or publish their image locks rather than silently rebuilding a tested release.

## Allowance and access

The December 5 local ledger contained $7.56 allocated plus $2.04 held, with no active review. Those $9.60 of reservations remain untouched. Local paid inference was disabled and its cap reduced to $9.60; the separate hosted ledger receives the remaining $5.40, preserving the authorized $15 aggregate ceiling. Each episode review remains bounded by $.44. No shared OpenRouter-account limit was changed, and provider wallet credit is not the dashboard allowance.

The marketing site is public. The studio and all `/api` routes require a shared demo username/password supplied privately. Existing browser sessions still isolate each visitor's reviews and media. The Basic Authorization header is stripped before proxying to application services. This gate is not an individual account system or invite quota. The separate session Anthropic feature is scoped to the guest browser session. HTTPS uses Caddy with persistent certificate state; application cookies are Secure and HttpOnly.

## Operator commands

Connect using the configured Google identity; public SSH is not open:

```bash
gcloud compute ssh fravli-demo --project=marky-513121 --zone=us-east1-b --tunnel-through-iap
sudo -i
cd /opt/fravli
docker compose -p fravli --env-file runtime.env -f current/compose.gcp.yaml ps
```

Normal restart preserves data and frozen images:

```bash
docker compose -p fravli --env-file runtime.env -f current/compose.gcp.yaml --profile speech up -d --wait
```

Do not use `down -v`, prune locked images, print `runtime.env`, or restore an old budget snapshot to replenish allowance. Before a later release, freeze admissions and finish/cancel active jobs, back up database and media consistently, and retain the prior source, image lock and configuration. Point `current` at the previous complete release only after checking schema compatibility, then run its image-only Compose. This first deployment has no earlier hosted application release to roll back to; stopping the new demo is the fallback.

Stop compute without deleting data:

```bash
gcloud compute instances stop fravli-demo --project=marky-513121 --zone=us-east1-b
```

The VM's scheduled stop is not deletion. Disk and reserved-IP charges continue afterward. Extending access requires deliberately changing both VM termination time and `DEMO_EXPIRES_AT`, retaining all existing reservations. Permanent teardown requires preserving anything needed first and deleting only this demo's instance/disk, address and named network resources.

## Estimated hosting cost

At published on-demand rates, approximately **$1.90/day** before egress, model charges, tax or credits: 24 × ($.06701142 VM + 50 × $.000136986 balanced disk + $.005 IPv4). Pricing sources: [Compute Engine](https://cloud.google.com/products/compute/pricing/general-purpose), [persistent disks](https://cloud.google.com/compute/disks-image-pricing), [external IPv4](https://cloud.google.com/vpc/network-pricing). Credit eligibility and remaining free-credit balance are unverified. This is an estimate, not a billing report or a free-tier claim.

## Initial December 5 verification

The release configuration passed six focused tests and independent review. An isolated Caddy test verified authentication for API/studio paths (including encoded variants), public marketing routing, health response and HTTP-to-HTTPS redirects. These checks do not substitute for external certificate or app tests.

External trusted HTTPS, public marketing, protected studio/API and Secure/HttpOnly session cookies passed. All nine hosted API integration checks passed (35.75 seconds), including ownership isolation, CSRF/origin enforcement, upload validation, idempotency, cancellation, media byte ranges and deletion. The first cold-authentication probe exceeded the test client's five-second timeout; the full run used a 30-second preflight timeout, and subsequent authentication requests measured below one second.

The real-browser fixture workflow passed with no page errors or provider calls: upload, source/evidence loading, seeking without autoplay, explicit playback, reload, themes, sidebar and deletion. Desktop light/dark and 320/390/768-pixel layouts passed overflow checks; desktop and mobile screenshots were visually inspected.

The image lock SHA-256 is `75d7c1b66601c36a6782530710987e85378026231d087a4087ccc1bd771ff967`.

All 13 locked images were verified as AMD64; the 11 running service image identities matched the lock and were healthy. The episode module hash matched source in the five backend containers.

The single hosted AI smoke used a repository-owned dialogue clip looped to 120.242 seconds. Upload, extraction and transcription reached the review stage, but OpenRouter rejected the request for insufficient account credit after 59.739 seconds overall. A read-only account check confirmed no usable provider balance. No AI result or valid category rating was generated, and no retry was made. The $.44 reservation remains held: cloud allowance $4.96 remaining of $5.40. Paid profiles are paused pending a funded connection; the fixture remains usable. This is a provider-funding blocker, not evidence that the video is flawless or that M2 passed.

The failed-review screen was also checked in a real browser: the credit error distinguishes provider credit from app allowance, source playback still works, all six cards remain unassessed without numeric scores, and the criterion dialog preserves the reason, Foxelli provenance and limits. Desktop/mobile layouts passed without page errors; this check triggered no new generation.

Initial recovery checks passed after pausing admissions and stopping writers. A PostgreSQL custom-format dump restored into an isolated, network-disabled scratch database with matching asset/review/call counts. The media archive restored to a temporary directory with all 279 file hashes matching. Scratch resources were removed. The private backup was copied off the VM and both payload checksums verified; runtime secrets are preserved separately in the private operator configuration, not the public repository. This is an initial restore check, not an automated off-site backup policy or a full alternate-host disaster-recovery exercise.

After the services restarted, HTTPS, the saved review, session access, media byte-range playback and the unchanged $.44 hold/$4.96 remaining allowance all passed. Only fixture mode is advertised as available while provider credit is exhausted. No earlier hosted release exists for a rollback demonstration; stopping the new instance is the fallback.

No hosted AI success, quality improvement or M2/M3 approval is claimed. Mo subsequently selected Foxelli’s offered Anthropic connection, confirmed that no key had arrived, and instructed submission to proceed without further paid AI testing. Keep live inference disabled; no top-up, key prompt or new test is scheduled. Any future activation needs the key, an agreed spending authorization and separate bounded validation, preserving all caps and holds. The existing direct Anthropic adapter supports frames/transcripts, not direct audio.


## December 6 — session Anthropic extension deployed

The [session-key contract and verification](27-SESSION-ANTHROPIC.md) records the current release. Native AMD64 images were rebuilt from `d380f42`, retaining unchanged database/gateway/speech images. The prior `07ff82d` release remains available; a new private database/media/config backup was taken before activation. No database migration or ledger reset occurred. Rollback restores the prior release symlink and its private runtime configuration; because no schema changed, the database remains in place. Restoring an old database solely to change spending balances is forbidden. No rollback exercise was needed or claimed.

Current image lock SHA-256: `26c0400404aa3efc73f2ff8919ccf15bb8fc650af14830d447c61077955eb1b7`. All 13 image references are AMD64; all 11 running service identities/health and five new credential-module hashes matched. Session mode is enabled, operator-funded inference remains disabled, and the Anthropic pin matches the December 5 revision. Private runtime configuration and the image lock were copied off the VM. The pre-update data backup remains on the VM; the earlier independently restored off-VM backup remains retained.

Real HTTPS session-key API and browser tests passed using deliberately fake keys without any provider request; keys were disconnected afterward. Nine hosted API regressions passed in 46.53 seconds, and the full real-browser fixture flow passed. The $5.40 limit, $.44 hold and $4.96 remaining allowance are unchanged. No paid AI call was made. Actual funded Anthropic inference and M2 quality acceptance remain pending.
