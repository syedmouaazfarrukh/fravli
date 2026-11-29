# Video AI design checklist

Use the parts relevant to the requested application; this is not a mandate to add every component.

## Evidence and product

- What does the brief actually score? Which categories are core versus optional?
- What does an actionable finding contain? What event is its timestamp anchored to?
- Which data is available now, promised later or inaccessible?
- Which decisions belong to the user, and which can be recommended without blocking research?

## Perception and timing

- Source PTS/time base, rotation, variable frame rate and audio offset are preserved.
- Proxy and clip-local times map back to original evidence.
- Sampling covers cuts and long shots; dense inspection is bounded and targeted.
- Full-frame context accompanies detail crops; crop failure has a fallback.
- Recurring character/scene comparisons handle uncertain identity and intentional change.
- Audio and lip-sync have actual temporal inputs and explicit unsupported states.
- Candidate verification is evaluated for both precision improvement and recall loss.

## Providers and cost

- Roles map to configured, tested model capabilities rather than an unrestricted dropdown.
- Native-video and frame-only baselines are distinguished.
- Endpoint/model version, sampling, structured outputs and retries are recorded.
- Keys and endpoints are operator-controlled; no browser credential leaks or arbitrary URL routing.
- Pre-call budget reservations include concurrent calls, uncertain timeout charges and output limits.
- Provider fallback respects locality, credentials and user scope.

## Jobs and state

- No long inference inside upload requests or volatile API background tasks.
- Lease claim, heartbeat, fencing and stale-attempt recovery are explicit.
- Artifacts/checkpoints survive restarts; duplicate calls and charges are acknowledged.
- User-visible partial/failure/cancellation states and category coverage are defined.
- Access control covers every asset, result and evidence endpoint; IDs alone are not authorization.
- File limits include decoded size/time, not only upload bytes.

## Evals

- Gold labels never enter inference or verification prompts.
- Frozen validation and development results are labelled honestly.
- Matching is one-to-one; generic/duplicate predictions cannot inflate recall.
- Reference metrics and human-adjudicated extras are both reported.
- Timing errors and unsupported categories are visible independently of semantic matches.
- Synthetic/fixture tests remain separate from real-world performance claims.
- Cost/latency include failed calls and retries, not just successful warm-cache runs.

## Local/cloud parity

- Local app plus cloud inference is distinguished from fully offline inference.
- Host/container model networking is documented for the actual OS.
- Media/database persistence and backup/restore are specified.
- Container architecture and baked frontend configuration match the deployment.
- Immutable releases, migration compatibility, readiness and rollback are concrete.
- Cloud service limitations and current prices come from primary sources.
- Planned commands are not represented as validated setup instructions.

## Update record

For each meaningful change record: decision ID, previous choice, new choice, authority/status, evidence date, affected docs/config/tests, remaining input and next action. Keep host/account secrets out of portable skill files.
