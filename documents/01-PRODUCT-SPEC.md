# Product specification

Status: design contract reviewed 2026-12-02. Mo's requested direction is a containerized creator-review studio with a separate public marketing site. The local application and limited analysis paths are implemented; review quality is not yet benchmarked or accepted. The first delivery must satisfy Foxelli's narrower episode-review brief. See the [acceptance audit](19-FOXELLI-ACCEPTANCE-AUDIT.md) for actual capability gaps and scoring requirements.

## Product purpose and scope

Fravli helps a person inspect a video, understand concrete problems and return to the exact evidence. The first supported use case is Foxelli's short AI-generated drama episodes. The broader direction includes recorded creator videos, with optional feedback on opening hooks, pacing and structure. That expansion needs its own human rubric and representative examples; performance on microdramas does not establish performance on YouTube or phone recordings.

Within microdramas, hook, slow stretches and cliffhanger assessment already belong to Foxelli's additional story category; they are not solely future creator features. The current dialogue-contradiction prompt does not implement that assessment. Lip sync is part of Foxelli's core visual-defect scope despite its separate coverage row in our UI.

| Delivery band | Included | Boundary |
|---|---|---|
| Foxelli handoff | Video-only upload, asynchronous review, source-aligned player, timecoded findings, critical/minor severity, coverage and clear failure states | No script, cast list or account required to complete the brief |
| Brand and public presence | Fravli logo, light-first studio shell, dark-mode setting, collapsible sidebar and separately containerized marketing site | Can progress alongside the core build; visual polish must not substitute for review quality |
| Product expansion | Login/signup, account-owned persistent library, settings and optional creator coaching | Requested direction; implement after the core submission path under separately scoped milestones |
| Later exploration | AI-assisted edits, before/after previews and export | No editing, rendering or one-click fixes promised in the first product |

This revises the earlier blanket exclusion of accounts and marketing. They now belong to the product roadmap; the Foxelli submission remains usable without signing up. Note editing and episode version management remain deferred. Internal model/profile/evaluation versions are reproducibility metadata, not a video-version feature.

## Core flow and acceptance

| Step | Required behavior | Acceptance |
|---|---|---|
| Upload | Accept the video alone; display supported formats, limits and processing destination | Fresh supported video accepted; invalid files explain the failure; upload cancellation is available |
| Review | Run an available operator-configured profile asynchronously | Durable stage progress and reconnect; never hold the upload request open for inference |
| Inspect | Player, timeline and time-ordered notes share the same source timebase | Selecting a note seeks to its onset without forcing playback; related evidence is accessible |
| Explain | Each finding has category, timecode, one sentence and critical/minor severity | A specific visible or audible defect is described without unsupported certainty |
| Coverage | Show which categories completed, were skipped or failed | Partial review cannot look like a fully checked clean episode |
| Configure | Operator configures providers; reviewer chooses among available profiles | No browser key exposure or arbitrary browser-supplied inference endpoint |
| Repeat | Review a new video without restarting the stack | Owner isolation, bounded job/spend limits and clear queue state |
| Delete | Remove an upload and its review through a clear action | Cancel pending work, explain retention limits and prevent stale jobs republishing deleted data |

Core categories are character consistency, continuity and visual defects, including lip-sync. Audio/story are additional. Severity rubric: critical materially breaks identity, action or comprehension; minor is a localized actionable distraction. Calibrate against human notes rather than treating this initial rubric as Foxelli's official wording.

A review is `partial` whenever a core category is disabled, unsupported or failed, even when every enabled check finishes. `completed` means the configured core coverage completed; it does not certify that the episode is defect-free. Sparse-frame evidence cannot establish lip-sync. A skipped or unsupported audiovisual check stays visibly unassessed.

## Findings, coaching and evaluation

The UI distinguishes three types of information:

| Information | User-facing treatment | Evidence and limits |
|---|---|---|
| Defect findings | Default Findings tab; timecode, category, severity, sentence and supporting evidence | Concrete observed inconsistency or artifact, with surrounding context checked |
| Creator coaching | Optional Coaching tab, labelled editorial suggestions | Time range, observed passage, rubric rationale and a proposed change; subjective interpretation remains explicit |
| Reviewer benchmark | Engineering report, outside the ordinary studio | One-to-one matching against human notes; recall, precision, time error, runtime and cost |

“Slow opening” or “weak hook” is a coaching interpretation unless a defined rubric and evidence justify it. Do not mix those suggestions into the defect count, use critical/minor severity as a taste score, predict virality or claim audience retention without actual audience data. Start with qualitative dimensions such as opening clarity, repetition and ending resolution. Add numerical ratings only after agreement with human reviewers is measured. No universal 0–100 video score is planned.

A finding may link two source moments when a continuity break emerges across shots. The primary timecode points to the later moment revealing the break; the earlier frame is retained as comparison evidence. A user can inspect both. Model confidence is not displayed as a calibrated probability.

## Workspace and access

The studio uses a collapsible sidebar with Upload, Library and Settings destinations as they become available. The main workspace supports portrait and landscape media without cropping the source by default. A right inspector holds findings and expandable evidence; a timeline below the player marks the selected interval. The [design system](08-DESIGN-SYSTEM.md) defines interaction and accessibility details.

For the Foxelli handoff, anonymous owner sessions isolate uploads; the Library destination can show that session's reviews once implemented and must disclose that it is not a permanent account archive. Do not display inactive product navigation as if it works. A configured invitation gate may protect the hosted demo without requiring a personal account.

The expanded product adds login/signup and account-owned persistent history. Anonymous-to-account migration must require possession of the existing session and explicit claim; it must not associate videos merely because an email or filename matches. Access authorization covers playback, evidence, reviews and deletion. Define email verification/recovery and retention before enabling public self-service signup. A browser settings page controls theme and available review preferences; provider credentials remain operator-managed initially.

## Public website and claims

The marketing site is a separate web application and container. It explains the product, shows a labelled sample studio view and links to the studio. It does not receive private uploads or own review state. Marketing pages can deploy independently while keeping the public route contract and shared brand tokens stable. Page and route details are in [the product vision](10-PRODUCT-VISION.md).

Do not publish customer media, strategist notes, testimonials, accuracy claims or Foxelli's logo without the appropriate permission and supporting evidence. Fixture demonstrations carry a persistent label; a live review must never silently fall back to fixtures. A live hosted submission must identify its actual live profile and any unavailable checks.

The supplied examples and annotations are private test inputs. The public submission contains a live link, code/run instructions and at most a one-page approach/accuracy write-up. No sample media or detailed private labels are published without permission.

## 🔌 Connections needed

| Input | Why pending | Verification enabled |
|---|---|---|
| Three sample videos and strategist notes | Not supplied | Validate issue coverage, severity and seeking on real episodes |
| Creator examples and agreed coaching rubric | Expansion use case has no labelled evidence | Human agreement and usefulness of hook/pacing suggestions |
| Access and retention policy | Anonymous handoff and account roadmap need concrete settings | Session/account isolation, deletion and expiry tests |
| Real model profile and budget | No live inference configured | Live end-to-end review and honest coverage display |
