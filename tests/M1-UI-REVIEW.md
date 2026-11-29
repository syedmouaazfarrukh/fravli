# M1 specialist UI review

Reviewed the studio independently for navigation accessibility, upload/review races, evidence navigation and error recovery. Source review found five issues; the master agent fixed them. Targeted browser recheck passed against `http://localhost:18730` on 2026-11-29.

| Finding | Verified behavior after correction | Result |
|---|---|---|
| Collapsed navigation lost accessible names | At desktop width, collapsed New review, Library and Settings links remain discoverable by their exact accessible names. | Pass |
| Mobile drawer left hidden links focusable | At 390px, the closed sidebar is inert. Opening moves focus inside, makes the main content inert, and contains repeated Tab/Shift+Tab. Escape closes it and returns focus to Open navigation. | Pass |
| Evidence frames lacked their own time controls | Joined two actual prepared-frame IDs to their source timestamps in a controlled fixture issue response. Both labelled evidence buttons seek the real player to the corresponding exact timestamp. | Pass |
| Deletion failure was hidden behind its modal | Intercepted the delete request with a controlled 503. The dialog closes and the visible error banner explains the failure. | Pass |
| Cancelling while review creation was pending still navigated | Held the actual POST `/api/reviews` response after the server accepted it, clicked Cancel upload, then released it. The UI sent cancel and asset-delete requests, stayed on `/studio/new`, returned to its empty state, and the review became inaccessible (404). | Pass |

All review work used the authored synthetic `apps/studio/public/demo.mp4` with the fixture profile. The paired issue injection checks interface behavior; it is not a model finding, accuracy result or backend validation result. No external inference or cloud deployment was performed. No browser page errors occurred in the final targeted run.

The first run stopped at a test-selector ambiguity because Next.js also renders an empty `role=alert` route announcer. Narrowing the assertion to the application's error banner resolved the test issue; no product change was required. The final run passed all five checks. The retained script supplies the required Origin header and asserts cleanup status; earlier local scratch runs did not assert that cleanup response, so residual synthetic fixtures follow normal expiry.

The portable targeted test script is `tests/browser_regressions.py`; evidence screenshot is `/tmp/fravli-targeted-ui/evidence.png`. These are local QA artifacts. The general API/browser regression suites provide repeatable repository-level integration coverage separately.

## Marketing privacy alignment

Updated the privacy page to describe configured seven-day media expiry, immediate access revocation on deletion, retried background physical cleanup, and retained database metadata, filenames, issue descriptions and deletion tombstones. Backups, logs and provider retention remain operator responsibilities. The page still describes a local developer preview without a public hosted deployment.

Rebuilt the marketing Docker image successfully and recreated **only** the marketing service using `docker compose -p fravli up -d --no-deps marketing`. Verified the new expiry/tombstone copy is served through the gateway. No other project's containers were touched.

## 🔌 Connections needed

| Input | Remaining verification |
|---|---|
| Mo's manual review | Visual and interaction acceptance under milestone step 7 |
| Live provider and strategist examples | Real inference/evaluation; fixture UI checks make no quality claims |
| Chosen GCP project and domain | Hosted release validation |
