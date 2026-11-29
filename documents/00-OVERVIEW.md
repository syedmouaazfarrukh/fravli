# Overview

[README](../README.md) is the main product and architecture blueprint. Fravli starts as a video-only upload/review/inspect tool for microdramas, with a broader creator studio roadmap. The current blueprint separates ten runtime containers, including marketing, studio, orchestration, media, review and AI services. The key outcome is accurate, actionable, timecoded notes, with transparent coverage and cost.

[Visual PDF](Fravli-Blueprint.pdf) and [product vision](10-PRODUCT-VISION.md) show the updated direction. Read in order: [product spec](01-PRODUCT-SPEC.md), [architecture](02-ARCHITECTURE.md), [stack](03-TECH-STACK.md), [evaluation](06-EVALUATION.md), [operations](07-OPERATIONS.md), [implementation plan](04-IMPLEMENTATION-PLAN.md), [decisions](DECISIONS.md).

Status: documentation and reusable design skill only. No runnable app, deployed URL or measured benchmark. The earlier [approach](APPROACH.md) is preserved as historical rationale; current decisions and the new blueprint take precedence.

## 🔌 Connections needed

| Input | Enables |
|---|---|
| Sample episodes/notes, live model access and later GCP destination | Evaluation and runnable deployment |
