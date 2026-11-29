# Fravli

**Catch the break in the story.**

An AI first-pass reviewer for microdramas, proposed for Foxelli's AI Engineer take-home. Fravli examines an episode shot by shot and returns actionable, timecoded issues beside the video.

## Status

2026-11-29: Fravli name selected by Mo; project folder prepared, source brief reviewed, and implementation approach drafted. No application, model integration, benchmark or deployment exists yet. Repository: [syedmouaazfarrukh/fravli](https://github.com/syedmouaazfarrukh/fravli). This session covers naming, setup and the proposed approach requested by Mo.

Read [the approach](documents/APPROACH.md) and [progress](documents/PROGRESS.md).

## The product

1. Upload a video; no script, cast list or additional input is required.
2. Analyze character consistency, continuity and visual defects; add audio and story findings where supported.
3. Inspect issues beside the player. Each has a timecode, category, one-sentence description, and critical/minor severity. Clicking seeks to the relevant moment.

Accounts, note editing and versioning are out of scope. The interface is deliberately small: upload, progress, player and issue list.

## Submission

Foxelli requires a working live link, repository with run instructions, and an approach/accuracy write-up of at most one page. The supplied PDF is retained locally in `source/` and excluded from future Git tracking. Sample media and strategist notes must also stay out of a public repository.

The brief says three days. The pasted email says Thursday next week; provisionally this means December 3, 2026 if the invitation was sent in the week of November 23. The attachment email's date is absent, so that calendar deadline is not independently confirmed. Plan for three focused build days with a buffer for handoff.

## 🔌 Connections needed

| Item | Why pending | What to provide | Verification enabled |
|---|---|---|---|
| Three example videos and strategist notes | Mentioned in the brief but absent from the attachment | Files or their download location | Actual recall, precision and timecode evaluation |
| Vision/audio inference | No provider chosen or connected | Available provider credentials and spend limit, or suitable local runtime | Fixture tests become real inference smoke tests and benchmarks |
| Hosting | Repository selected; no deployment created | Authorized host | External upload/review/seek smoke test |
