# Product specification

Status: proposed implementation contract derived from the supplied brief.

## Core flow and acceptance

| Step | Required behavior | Acceptance |
|---|---|---|
| Upload | Video alone; no cast/script request; validate constraints | Supported fresh video accepted, invalid files explain the failure |
| Review | Run configured profile asynchronously | Durable progress; output timecode/category/one sentence/critical-or-minor |
| Inspect | Player next to time-ordered notes | Selecting a note seeks to source-aligned moment |
| Coverage | Explain disabled or failed analysis | Partial review cannot appear as a fully checked clean episode |
| Configure | Operator chooses model profiles; reviewer may select available profile | No browser key exposure; unsupported modalities rejected or labelled |
| Repeat | Different videos without restarting the application | Session isolation and bounded queue/spend |

Core categories are character consistency, continuity and visual defects including lip-sync. Audio/story are additional. Severity rubric: critical materially breaks identity, action or comprehension; minor is a localized actionable distraction. Calibrate with human notes rather than treating this initial rubric as Foxelli's official wording.

Exclude account systems, note editing, episode version management, video editing/export, fine-tuning, training datasets and automated release approval. Product notes assist a strategist; they do not certify a video as defect-free. Model profile versions and eval run versions are internal reproducibility metadata, not a user-facing episode version feature.

The examples/annotations are private test inputs. The public submission contains a live link, code/run instructions and at most a one-page approach/accuracy write-up. No sample media or detailed private labels are published without permission.

## 🔌 Connections needed

| Input | Enables |
|---|---|
| Sample media and human notes | Validate limits, severity and expected issue coverage |
