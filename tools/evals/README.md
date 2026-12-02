# Evaluation runner

`run` submits media through the same product API as the studio. `score` runs offline and reads human labels and explicit adjudication decisions. There is no separate inference implementation and no automatic semantic judge.

Run from the repository root with Python 3.11+ and `httpx` installed. Store manifests, labels, media and outputs under ignored `data/`; never commit customer material.

A private run manifest contains only:

```json
{
  "episodes": [
    {"episode_id": "example_01", "path": "media/example_01.mp4", "sha256": "REPLACE_WITH_ACTUAL_SHA256", "split": "development"}
  ]
}
```

Paths resolve relative to the manifest. The runner checks source hashes and rejects unexpected fields, including annotation fields. Select the frozen profile explicitly; `fixture` is nonbillable and produces simulated results, not accuracy evidence.

```bash
python -m tools.evals run \
  --manifest data/eval/manifest.json --profile fixture --split development \
  --output data/runs/fixture-001 --base-url http://localhost:18730
```

For the Compose tool, precreate the private output directory and run as your host user so bind-mount writes also work on Linux. No world-writable permissions are needed:

```bash
mkdir -p output/evals
docker compose -p fravli run --rm --build --user "$(id -u):$(id -g)" evals \
  python -m tools.evals run \
  --manifest /data/eval/manifest.json --profile fixture --split development \
  --output /output/fixture-001 \
  --base-url http://gateway:8080 --origin http://localhost:18730
```

The service mounts `data/` read-only at `/data` and `output/evals/` at `/output`. Adjust `--origin` to the deployment's `APP_ORIGIN`; using internal DNS does not bypass CSRF/origin checks. The current image has no Git checkout, so `code_commit` can be null in container runs; record the tested source/image revision alongside any M1 run, and do not present fixture runs as reproducible live benchmarks. The output directory must not already exist. Each episode records its result, observed status transitions and end-to-end wall time. Failed reviews remain in the run summary and produce a nonzero exit status. The API response carries available profile/usage/coverage metadata; unavailable timing or provider details are not invented. By default, server media is deleted after results are saved; use `--keep-media` for manual inspection under the configured retention policy. Output predictions contain evidence IDs, not downloaded evidence files; preserve media if evidence review is needed before adjudication.

Private labels use the schema in [the evaluation specification](../../documents/06-EVALUATION.md), one JSON object per line. Human adjudication is a separate JSON file:

```json
{
  "pairs": [
    {"prediction_id": "issue_1", "note_id": "note_1", "same_defect": true, "localized": true, "rationale": "Both refer to the glass disappearing at this cut."}
  ],
  "classifications": {"issue_2": "additional", "issue_3": "false", "issue_4": "duplicate", "issue_5": "unresolved"}
}
```

Only include classifications for unmatched predictions. Missing classifications become `unresolved`, never automatically false. Each positive semantic pair needs a human rationale and explicit localization confirmation before timed matching. Category similarity and timestamp overlap alone never establish semantic equivalence. One prediction can match at most one note, and vice versa. Matching uses maximum cardinality, so greedy matching cannot undercount a valid alternative.

```bash
python -m tools.evals score \
  --predictions data/runs/fixture-001/example_01.json \
  --labels data/eval/labels.jsonl --adjudication data/eval/adjudication-01.json \
  --output data/runs/fixture-001/score-01.json
```

Scoring refuses an empty reference set unless `--allow-empty-labels` explicitly identifies a confirmed clean clip. Default point tolerance is 1,000ms, expanded only by recorded annotation precision. Range annotations require temporal overlap and human localization. Untimed notes remain visible separately; they cannot create timed matches. `semantic_reference_recall` includes explicitly adjudicated untimed matches, while `reference_recall` reports localized timed matches divided by all supplied references; report both and disclose untimed counts. Broad prediction ranges cannot claim a point merely by containing it. Reports preserve the counts `P = M + A + F + D + U`, null denominators, independent category disagreements, semantic-but-mistimed pairs and supplied-label-only severity agreement. The CLI scores one episode at a time; pool raw counts, not per-episode percentages, when preparing a report.

This M1 tool establishes an auditable evaluation path. It does not yet freeze provider response snapshots, automate ablations, report a benchmark, or replace a human strategist. Those additions belong to M2 after the reference examples arrive.

## 🔌 Connections needed

| Input | Why pending | Test enabled |
|---|---|---|
| Private reference videos/notes | Received; kept outside inference and public Git | Real matching and recall after adjudication |
| Human adjudication | Semantics/actionability cannot be inferred from labels alone | Verified matches/additional findings |
| Model access and budget | Initial profile is fixture-only | Live accuracy/cost/speed |
