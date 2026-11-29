---
name: ai-video-app-design
description: Research and design video-analysis AI applications, model adapters, evaluations, and local/cloud deployment blueprints. Use for architecture work or maintaining an existing video AI design through an implementation handoff; not for standalone video generation or an implied production deployment.
---

# AI video app research and design

Produce a buildable, evidence-backed blueprint and keep its decisions current. Honor the requested product, repository, deployment direction and existing working agreement. Research/design scope does not itself request implementation, cloud provisioning, paid inference or publication of customer artifacts.

## Establish the evidence

Read the applicable project guidance, README, decision/progress records and provided brief. Inspect current source and Git state before describing what exists. Label each important statement as a source requirement, user decision, architect recommendation, assumption or measured result. Keep the original brief and sensitive media in the established private location.

Research unstable claims through current primary documentation: model modalities/versions, pricing, SDK contracts, cloud runtime limits and deployment paths. Record links and dates where they support decisions. Do not call a product the best based on vendor claims or marketplace rankings. Prefer a small set of maintained, directly relevant skills; inspect provenance, instructions and dependencies before installing anything requested by the user.

## Make the architecture concrete

Use [the design checklist](references/design-checklist.md) for relevant decisions. Explain the complete upload-to-result flow, component boundaries, durable state, asynchronous job lifecycle, failure/recovery behavior, media storage, identity/access and deployment topology. Choose diagrams for the audience: retain an accurate protocol/source diagram, and when requested create illustrated architecture and interface concepts with image generation. Check every service label and boundary against the architecture contract; label concepts and illustrative data honestly. Keep project assets and their prompts in the repository. For containerized designs, distinguish runtime services, on-demand tools and volumes; specify protocol/schema ownership rather than treating process separation as sufficient architecture.

For perception, specify how evidence is selected, cropped, timestamped and compared. Preserve source presentation timestamps through proxies and clips. Identify what a whole-video pass misses and how the proposed method will test that hypothesis. Describe motion/audio requirements separately from still-image reasoning; lip-sync cannot be proven from sparse frames or transcripts alone.

For model portability, define roles and tested capabilities per model/endpoint. API compatibility is not modality compatibility. Specify structured outputs, usage accounting, bounded retries and the behavior for unsupported categories. Local web hosting is not the same as local inference. Do not silently turn a local-only profile into cloud calls.

## Design the evaluation before claiming accuracy

Keep episode quality assessment separate from reviewer accuracy. Define gold annotation format, one-to-one issue matching, temporal tolerance, duplicates, additional true findings, ambiguous cases and human adjudication. Keep labels out of inference. Use an honest development/validation split and preserve the first held-out result when later tuning changes its status.

Report raw counts, recall, precision/actionability, timestamp error, coverage, cost and latency. Distinguish mocked plumbing tests, synthetic defects and real editorial benchmarks. Evaluate baseline and staged ablations with controlled inputs/models. A self-reported confidence or generic video-quality score is not ground truth. Missing datasets mean metrics are unavailable, not estimated.

## Write a truthful handoff

Make the README the entry point, with deeper architecture, evaluation, operations and decision files only where useful. Provide concrete setup/run/deploy contracts for intended users, but mark commands as planned when files/services do not exist. Do not create fake runnable scaffolding solely to make documentation appear complete.

Local and cloud runbooks should cover prerequisites, secret configuration, model access, migrations, launch, health, upload/review/seek, failure diagnosis, shutdown, immutable releases, backup and rollback. Size resources from measurements when available and label initial guesses. Include cloud egress, storage and networking in cost discussions. Keep confidential source material, datasets and credentials out of public repositories.

Finish with a phase plan, decision register and a table linking each future change to the documents/config/tests that must be updated. Honor the project's existing manual-test gates; do not invent new approval requirements or treat documented decisions as implemented.

## Maintain through later turns

When the user supplies a new decision, record its acceptance and revise dependent documents. Preserve the original objective unless explicitly replaced. Report what changed, the evidence, what remains uncertain and the next decision/action. Do not create scheduled updates unless requested.

When implementation is later authorized, check drift between the blueprint and actual code before updating runnable instructions. Promote `proposed -> accepted -> implemented -> validated` only with the relevant evidence. Record test dates, model/config versions and benchmark artifacts; remove stale claims of pending access once resolved.

## Validate this design output

Check internal links, diagrams, configuration examples, terminology and consistency between README and detailed docs. Confirm all referenced runnable paths either exist or are clearly future contracts. Verify source/private artifacts remain excluded before any authorized push. Validate the skill's own frontmatter and references when editing it. End with outstanding dependencies and the live tests they enable.
