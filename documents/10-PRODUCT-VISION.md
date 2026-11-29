# Product vision and public website

Status: design proposal updated 2026-11-29. This document expands the Foxelli take-home into Mo's longer-term Fravli direction without changing the first submission's required upload/review/seek behavior.

## The intended experience

A creator arrives at a simple public website, opens the studio and uploads a video. Fravli prepares the media and produces evidence-backed findings. The creator sees the original portrait or landscape video, a timeline marking relevant moments, and a right-hand inspector. Selecting a note returns them to the source moment and, when useful, a comparison frame. Coverage explains what the system did and did not inspect.

The first product answers “What should I inspect in this video?” Later creator coaching can answer “How could I make this passage clearer or more engaging?” AI editing is a subsequent product decision: any edit would need a preview, an explicit apply action, preservation of the original and new quality checks. It is not represented as working functionality in the initial interface.

## Website and studio ownership

Use one public origin initially, with routing owned by the gateway. The marketing and studio are separately built web applications with separate runtime containers. They share versioned brand tokens/assets through a build-time package; neither requires a runtime dependency on the other's server.

| Route | Owner | Purpose |
|---|---|---|
| `/` | Marketing | Public landing page |
| `/how-it-works` | Marketing | Explain review, evidence, coverage and limitations |
| `/privacy` | Marketing | Actual operator's upload, provider-processing and retention policy |
| `/studio/new` | Studio | Upload and start a review |
| `/studio/reviews/:id` | Studio | Player, findings, evidence and progress |
| `/studio/library` | Studio | Session history initially if built; persistent account library in expansion |
| `/studio/settings` | Studio | Theme and available review preferences |
| `/studio/login`, `/studio/signup` | Studio, expansion | Account access; not a prerequisite for Foxelli's handoff |
| `/api/*` | API | Authorized review, media, evidence, configuration and access operations |

The studio owns its `/studio` asset/base path, including framework assets; route smoke tests must catch collisions with the marketing application's own framework paths. Direct links, reloads and back/forward navigation must work through the gateway locally and on GCP. Avoid an independent public storage or internal-service endpoint.

The website can still render when analysis is unavailable. The studio CTA may open a clear service-status explanation; it must not imply that a new review was submitted. This separation supports independent marketing changes without restarting analysis workers.

## Landing-page content

| Section | Proposed content | Truthfulness requirement |
|---|---|---|
| Header | Fravli wordmark, How it works and Open studio | Working links only; account links when available |
| Hero | “Catch the break in the story.” Supporting copy: “Review your video, inspect the evidence, and find the moments worth another look.” | Use “concept” or availability language while prelaunch |
| Studio preview | Light studio with a portrait clip and timecoded findings | Persistent illustrative-demo label; use owned or generated sample media |
| Three steps | Upload your video → Review the findings → Inspect each moment | Match the deployed workflow |
| What it checks | Character consistency, continuity and visual defects; audio/story coverage where enabled | List actual configured coverage, not every possible model feature |
| How evidence works | Timecodes, paired frames and coverage limitations | Explain that suggestions need human review |
| Privacy and control | Where uploads are processed, retention and deletion | Publish the policy matching runtime configuration |
| Final CTA and footer | Open studio, GitHub and privacy link | No invented usage counters, customer logos or testimonials |

A pricing page, waitlist, newsletter, CRM and tracking stack are not prerequisites for this demo. If introduced later, they require a concrete product purpose and data policy. The marketing site is not an upload proxy and does not embed customer media into a public build.

## Product expansion order

1. Establish the reliable Foxelli review path and measure actual defect-finding quality.
2. Finish the branded studio and public website alongside that core, with separate marketing review checkpoints.
3. Add account ownership, persistent library and account lifecycle only when their recovery/retention behaviors are ready.
4. Add creator coaching against representative videos and a human-agreed rubric; retain a distinct Findings tab.
5. Explore AI edits through a separate scope and evaluation plan, preserving the original and showing before/after evidence.

The implementation plan owns milestone numbering, assignments and gates. The master agent coordinates scope and integration; product and marketing agents work on distinct modules; review/test work verifies both and the shared contracts. A marketing checkpoint can be accepted separately without implying that model quality or the entire milestone has passed.

## 🔌 Connections needed

| Input | Why pending | Verification enabled |
|---|---|---|
| Logo/studio concepts and visual feedback | Brand exploration is underway | Final brand assets and marketing review |
| Public origin and deployment configuration | Domain/GCP project not selected | Same-origin route, CTA, direct-link and TLS checks |
| Operator's processing and retention decisions | Privacy text must match actual operation | Accurate privacy page and deletion behavior |
| Human-rated creator examples | Broader audience has no evaluation set | Coaching usefulness and rubric agreement |
