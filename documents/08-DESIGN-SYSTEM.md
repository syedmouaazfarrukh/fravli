# Interface design constraints

Build a compact review workspace, not a marketing site or video editor. Desktop: vertical video on the left, time-ordered issue list on the right. Narrow screens stack player and notes. Keep the player accessible while inspecting a selected issue.

Use a restrained neutral palette, readable type, visible keyboard focus and text labels alongside severity colors. Each issue shows category, timecode, critical/minor severity and one sentence; evidence comparison can expand beneath it. Avoid model internals in the ordinary flow except profile selection, coverage, limitations and optional cost/runtime details that inform the user.

Required states: empty/uploading, validating, queued, preparing, analyzing, verifying, completed, partial, failed and cancelled. Progress names the current stage rather than showing invented precision. Fixture results have a persistent unmistakable badge. Disabled categories have reasons. Keyboard selection seeks the video without forcing autoplay.

Use accessible labels for file upload and playback controls; show file-size/duration limits before upload. An empty issue list must show coverage and say no verified findings rather than “perfect video.”

## 🔌 Connections needed

| Input | Enables |
|---|---|
| Real example findings and media | Verify readable notes, evidence layout and precise seeking |
