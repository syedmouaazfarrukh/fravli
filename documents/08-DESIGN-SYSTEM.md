# Interface and visual design

Status: proposed visual and interaction contract, updated 2026-11-29. Generated logo, architecture illustrations and studio concepts are design explorations; they are not screenshots of working software. The [product specification](01-PRODUCT-SPEC.md) defines delivery scope.

![Studio concept with illustrative data](assets/fravli-studio-concept.png)

[Logo concept](assets/fravli-logo-concept.png) · [Generation prompts](assets/PROMPTS.md). The image uses illustrative findings and shows roadmap navigation; it is not proof these features exist. Final tokens, exact time labels and interactions follow this specification.

## Direction

Fravli should feel like a calm video-review studio: predominantly white, near-black typography, fine neutral borders and restrained mint/teal accents. Keep the working interface compact enough to show a video and its evidence together. Dark mode is a first-class theme option, with the user's saved choice taking precedence over the system preference.

Use a simple Fravli mark with a readable wordmark in the expanded sidebar and public header. An abstract frame/aperture or letter-F direction can communicate video inspection without suggesting automated approval. Image-generated branding is a concept reference; the implementation needs an original, verified scalable SVG asset and small-size favicon. Do not treat a generated check symbol as a claim that a video is approved.

Use a consistent Feather-style outline icon family with adjacent text in primary navigation. Review licensing and choose one maintained set during implementation. Decorative editorial doodles and generated illustrations belong in the marketing hero or empty-state art, with restraint. They should not cover video evidence, issue text or controls. Keep avatars optional; a generic generated face is not the user's identity or a testimonial.

## Initial tokens

These values are starting design choices, not validated accessibility results. Check every actual foreground/background pair during implementation.

| Token | Light | Dark | Use |
|---|---|---|---|
| Canvas | `#FAFBFA` | `#111715` | Application background |
| Surface | `#FFFFFF` | `#18211E` | Panels and cards |
| Primary text | `#17211D` | `#F3F7F5` | Body and headings |
| Secondary text | `#52625B` | `#B6C6BE` | Metadata and help |
| Border | `#DDE5E0` | `#35483E` | Separators; stronger focus treatment separately |
| Action | `#0B6B50` | `#8DE3C4` | Buttons, links and selected outline |
| Selection wash | `#E5F7EF` | `#203E32` | Selected finding and navigation |
| Critical | `#A53336` | `#FFB1B3` | Label plus icon/text, never color alone |
| Minor | `#73541B` | `#E8CD90` | Label plus icon/text, never color alone |

Use one readable sans-serif family with system fallbacks; tabular numerals for timecodes. Start with a 16px reading size, a 4px spacing grid, 12–16px card radii and restrained shadows. The timeline may be denser, but controls must remain usable by touch and keyboard. Avoid gradients behind findings, oversized dashboard metrics and decorative charts that imply measured quality.

## Studio layout

| Region | Content and behavior |
|---|---|
| Left sidebar | Fravli mark/wordmark; New review, Library and Settings when implemented; collapse button; account controls in the account phase |
| Top bar | Video title, job status, review profile summary and clear New review action; no fabricated overall score |
| Center canvas | Source-aligned player, fit control and playback controls; portrait 9:16 or landscape 16:9 within the same bounded workspace |
| Timeline | Source time ticks, current playhead and finding markers; marker selection matches the finding and seeks the player |
| Right inspector | Findings default; optional Coaching tab later; category/severity filters; count of currently visible notes; coverage summary |
| Evidence expansion | Selected issue sentence, source time range, paired frames or short synchronized window, and a concise reason; original evidence remains accessible |

A desktop starting layout is approximately 224px sidebar, flexible center and 360–400px inspector. Collapse the sidebar to an icon rail when useful; tooltips and accessible names remain available. On tablet, the inspector can become a switchable panel. On a narrow screen, stack the player and findings, keep the selected-note context visible and use a navigation drawer. Never squeeze a portrait frame until the defect cannot be inspected; offer a larger evidence view.

Do not stretch or crop source video to fill a fixed canvas. Letterbox/pillarbox as needed; preserve rotation metadata. The fit/zoom view changes display, not evidence coordinates. The player, markers and issue timestamps share source-time mapping even if playback uses a transcoded proxy.

## Interaction contract

- A finding click selects its marker and seeks to its primary source time. It does not force autoplay; the user chooses playback.
- Paired continuity evidence provides two labelled source times, such as Earlier / Break observed, each independently seekable.
- Timeline markers have a non-color cue and accessible label including time, category and severity. Overlapping markers expose a list rather than an unreadable pile.
- Filters change the visible list and markers consistently; show “3 of 8 findings” when filtered, not a misleading total. Those numbers must be actual results.
- On reconnect, restore server state and selected note where possible. Stage progress is qualitative unless a true completed/total unit count exists.
- Upload accepts drag/drop and an ordinary file picker. Show limits, processing destination and retention help before sending media.
- Cancellation explains that an already dispatched provider call may still complete and incur cost. Rerun requires an explicit action and a fresh cost check.
- Delete is a deliberate action with consequences stated clearly; confirmation is appropriate for the user's uploaded media.
- Coaching suggestions may propose an edit in words. Do not render an active “Apply AI fix” button before editing exists.

## State matrix

| State | User sees | Action |
|---|---|---|
| Empty | Brief instruction, supported files and upload limits | Choose or drop video |
| Uploading | Real byte progress where available; filename | Cancel upload |
| Validating | Validation stage without invented percentage | Cancel; clear error if unsupported |
| Queued | Waiting state; queue position only if reliably known | Cancel; leave and reconnect |
| Preparing | Media preparation stage | Inspect available playback; cancel |
| Analyzing / verifying | Current stage and honest coverage-in-progress | Playback if ready; cancel |
| Completed with findings | Ordered notes, coverage and inspected categories | Seek, filter, inspect evidence |
| Completed without findings | “No verified findings” and coverage | Inspect video; no “perfect video” badge |
| Partial | Completed findings plus prominently incomplete checks and reasons | Inspect existing evidence; explicit bounded retry if available |
| Failed | Clear stage-level failure and recoverability | Retry when appropriate; replace upload if invalid |
| Cancelled | Work stopped; partial outputs identified as incomplete | Start an explicit new review |
| Expired or deleted | Media unavailable and retention explanation | New upload; no broken player masquerading as loading |
| Fixture demonstration | Persistent “Demo data — no AI review” badge | Explore known sample interactions; opt into live review separately |

Warnings should be concrete: “Lip-sync was not assessed: the selected profile has no synchronized audiovisual check.” Do not hide missing checks behind a green completion state. Model/provider diagnostics belong in optional details except where they change a user's decision or explain a limitation.

## Accessibility and motion

Aim for [WCAG 2.2 AA](https://www.w3.org/TR/WCAG22/) and validate against the actual implementation (W3C recommendation checked 2026-11-29). Provide keyboard access, visible focus, correct labels, semantic headings and sufficient contrast in both themes. A collapsed sidebar remains understandable to assistive technology. Announce status updates without repeatedly interrupting reading; errors receive clear context and recovery instructions.

Do not rely on severity color, hover, precise dragging or sound alone. Provide keyboard-operable seek controls and selectable timecodes. Dialogs and evidence drawers manage focus and return it to their opener. Respect reduced motion and avoid autoplay. If generated transcripts or captions are offered later, label their origin and allow errors to be recognized; they are not guaranteed ground truth. Verify keyboard flow, a screen-reader smoke test, text zoom and narrow-screen layouts as part of the manual handoff.

## Marketing visual language

Reuse the logo, typography and accent tokens while allowing more whitespace, an editorial hero illustration and subtle doodle annotations around a sample video frame. The product CTA leads to the studio. Explain the real upload → review → inspect flow with a clearly labelled sample and no invented benchmark percentages, customers or testimonials. Public pages must remain useful when the review service is temporarily unavailable. See [marketing and route ownership](10-PRODUCT-VISION.md).

## 🔌 Connections needed

| Input | Why pending | Verification enabled |
|---|---|---|
| Generated visual concepts and Mo's feedback | Visual direction is proposed | Final logo, layout and brand acceptance |
| Real example findings and media | Current studio concepts use illustrative data | Readability, paired evidence and precise seeking |
| Working UI | No application exists yet | Keyboard, contrast, screen-reader, responsiveness and both-theme checks |
