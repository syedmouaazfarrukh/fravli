# GCP release materialization

The standalone release is derived from the tracked local Compose topology. It preserves service isolation, health checks, bounded resources, database/media/model volumes and provider-key isolation. Only Caddy publishes ports 80 and 443. Caddy terminates HTTPS, and API cookies are always Secure with the exact HTTPS origin. A shared HTTP Basic gate protects both the studio and API by default; marketing and the non-sensitive gateway health response remain public. The gate is a demo access control, not individual user accounts. Existing per-browser sessions still isolate reviews.

Generate without reading or expanding any private environment file (Python with PyYAML required):

```sh
python3 scripts/build_release.py --image-prefix fravli --release SOURCE_SHA --output /opt/fravli/releases/SOURCE_SHA/compose.gcp.yaml
```

`image-builds.json` maps each custom image to its source-relative build context, Dockerfile/target and linux/amd64 platform. Build those images sequentially from the matching source checkout; the same speech image serves both preparation and inference. Pull the declared Postgres/Caddy versions for linux/amd64. The generated Compose has no build directives or private evaluation-data mounts.

Before launch, inspect **every** image on the target VM and save a JSON map of Compose service name to its immutable `sha256:...` image ID, or use registry `repository@sha256:...` references. Then rerun the generator with `--image-lock /private/path/image-lock.json`. A complete map is required, including database, Caddy and one-shot services. Local-ID releases use `pull_policy: never`; do not prune their images while the release or rollback depends on them. Registry digests can be fetched if missing. The first unlocked generation is a build plan, not the final deployment artifact.

For this small dedicated demo VM, building sequentially on an isolated linux/amd64 VM and freezing image IDs is a practical release option. This is an explicit exception to the earlier registry-based proposal. Use a sufficiently sized build disk and memory; no production traffic should be on that VM while its initial images build. Save the source SHA, image lock and generated release together. Keep the prior complete release for rollback and do not overwrite image IDs.

Place runtime configuration in a separate mode-0600 file and pass it with `--env-file`; never commit it or print resolved `docker compose config`. Generate fresh database/internal credentials for this installation. Set `FRAVLI_HOST` to the public DNS hostname pointing at this VM, `DEMO_USERNAME` and a Caddy bcrypt `DEMO_PASSWORD_HASH` (single-quote the hash in the env file so its dollar signs are literal). Only the AI gateway receives the chosen provider key. Set the explicitly authorized allowance and transcription/provider flags; a fresh database is a separate allowance ledger and must not silently duplicate the local spending cap.

Use the stable Compose project name `fravli` for every release so named volumes persist:

```sh
docker compose -p fravli --env-file /opt/fravli/runtime.env -f /opt/fravli/releases/SOURCE_SHA/compose.gcp.yaml up -d --wait db media-store
docker compose -p fravli --env-file /opt/fravli/runtime.env -f /opt/fravli/releases/SOURCE_SHA/compose.gcp.yaml run --rm migrate
# If transcription is enabled, prepare the bounded CPU model before starting speech.
docker compose -p fravli --env-file /opt/fravli/runtime.env -f /opt/fravli/releases/SOURCE_SHA/compose.gcp.yaml run --rm speech-prepare
docker compose -p fravli --env-file /opt/fravli/runtime.env -f /opt/fravli/releases/SOURCE_SHA/compose.gcp.yaml --profile speech up -d --wait
```

Verify HTTPS trust, HTTP-to-HTTPS redirect, public marketing, unauthenticated 401 on `/studio` and `/api`, and successful authenticated fixture upload/review/seek/deletion. Check the actual allowance separately before any paid review. Do not copy client samples, private evaluations, local sessions or provider credentials into build contexts. Back up the database and media volumes privately before subsequent releases; never use `down -v` to update or roll back.

`--public-studio` deliberately disables the access gate and omits the password variables. It is not the recommended submission setup while a shared paid key is enabled. Keep the gate unless the owner explicitly chooses public access.
