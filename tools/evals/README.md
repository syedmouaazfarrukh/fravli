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

Only include classifications for semantically unmatched predictions, including duplicate or unresolved alternatives. A correct semantic match with a wrong timestamp is still a match; do not classify it as false or unresolved. Missing classifications become `unresolved`, never automatically false. Each positive semantic pair needs a human rationale and explicit localization confirmation before timed matching. Category similarity and timestamp overlap alone never establish semantic equivalence. One prediction can match at most one note, and vice versa. One shared assignment maximizes semantic cardinality first, then maximizes the number of human-confirmed, timing-eligible pairs within that cardinality. Sorted IDs and deterministic residual-path traversal break remaining ties; reordering inputs cannot change the result. Timing can never sacrifice an identified issue or produce a conflicting second assignment.

```bash
python -m tools.evals score \
  --predictions data/runs/fixture-001/example_01.json \
  --labels data/eval/labels.jsonl --adjudication data/eval/adjudication-01.json \
  --output data/runs/fixture-001/score-01.json
```

Scoring refuses an empty reference set unless `--allow-empty-labels` explicitly identifies a confirmed clean clip. Default point tolerance is 1,000ms, expanded only by recorded annotation precision. This is Fravli's disclosed convention, not a Foxelli-specified tolerance. Range annotations require temporal overlap and human localization. Untimed notes remain visible separately; they cannot create timed matches. Broad prediction ranges cannot claim a point merely by containing it.

### Score report v2

Reports now carry `schema_version: 2` and `policy.version: 2`. Re-score saved predictions and adjudications offline when comparing old experiments; do not pool v1 and v2 metrics without migration. No model calls are needed.

- `S` is the maximum one-to-one semantic match count; `T` is its correctly localized/timing-eligible subset. The partition is **`P = S + A + F + D + U`**. For field compatibility `M` remains, but aliases **S**, not the old timed-match count.
- `reference_recall` and `semantic_reference_recall` are `S/G`; `reference_precision` is `S/P`; `timed_reference_recall` is `T/G`. Misses are `G-S`. Actionability uses `(S+A)/(P-U)`: correct-but-mistimed findings do not inflate false positives or unresolved counts.
- `matches` contains the unified semantic assignment, each with `timing_correct`. `timed_matches` and `semantic_only_matches` partition those exact pairs. No separate rematching occurs.
- `timing.timed_semantic_matches` counts pairs with calculable onset errors, not correct timing. `correctly_localized_matches` is T; `correct_localization_rate` is T divided by the number with calculable onset errors. `within_tolerance_rate` retains the separate numeric-only timing measure; it does not assert human localization. Raw errors, median/max, and untimed reference IDs remain available.
- Severity agreement and category confusions use the semantic assignment, including mistimed hits. Only supplied reference severity participates.
- Null denominators stay null. With no predictions and nonempty references, recall is zero while precision and false-positive share are undefined. Unknown actionability is unresolved, never automatically false. A duplicate needs explicit adjudication.

The CLI scores one episode at a time; pool raw counts, not per-episode percentages. This policy does not create an official weighted Foxelli total: no normalization or pass formula was supplied.

This M1 tool establishes an auditable evaluation path. It does not yet freeze provider response snapshots, automate ablations, report a benchmark, or replace a human strategist. Those additions belong to M2; the received reference examples remain private and need adjudication.

## Offline completion inventory

`python -m tools.evals.report` reconciles a frozen anonymous corpus, one ledger row for **every original note**, and every saved attempt. It performs no inference or automatic judgment. The JSON/Markdown output is constructed from allowlisted aggregate fields; source text, model descriptions, source hashes and private paths never appear. Keep inputs private and review any output before publication.

```bash
python -m tools.evals.report \
  --corpus data/eval/corpus.private.json \
  --ledger data/eval/note-adjudication.private.json \
  --attempts data/eval/attempts.private.json \
  --output output/evals/completion-inventory
```

The output directory must be new. Corpus rows contain `episode_id` (anonymous, such as `episode_01`), `version`, `source_sha256`, `duration_ms`, `expected_notes` and `expected_replies`. Ledger rows contain `note_id`, the same episode/version/hash, `timestamp_ms` (or null), `reply_count`, `coverage` (`all`, `partial`, `none`, `context_required`, `unresolved`) and `human_confirmed`. Confirmation requires `adjudicator_kind: "human"` and a nonempty `rationale`; assistant proposals remain unresolved. Preserve source text/replies in a separate immutable private ledger. Hash/version mismatches, missing originals, duplicate IDs and note/reply-count discrepancies fail closed. Out-of-range and untimed notes remain visible.

Attempt rows contain `attempt_id`, episode/hash, `kind` (`live`, `fixture`, `replay`), `status`, `candidate_count` (or null), `retained_count`, `actual_cost_usd`, `reserved_usd`, `wall_seconds` and `inference_seconds` (unknown fields are null). Fixtures/replays never satisfy live coverage. All attempts remain visible, including failures and repeated runs; repeats are not independent episodes. Candidate minus retained counts describes attrition only: true hits lost and false claims removed remain unknown without adjudication. Sum known provider costs separately from unknown costs and reservations. Do not substitute inference-stage timing for full wall time.

This inventory deliberately leaves semantic recall, actionability, timing accuracy and atomic-reference counts null. Use the existing **score** command for frozen references and explicit prediction/reference adjudications; compare first-pass and retained snapshots separately under the same labels and policy. The inventory is a completeness check, not a benchmark, and does not invent a normalized Foxelli grade.

## 🔌 Connections needed

| Input | Why pending | Test enabled |
|---|---|---|
| Private reference videos/notes | Received; kept outside inference and public Git | Real matching and recall after adjudication |
| Human adjudication | Semantics/actionability cannot be inferred from labels alone | Verified matches/additional findings |
| Model access and budget | Frame baseline connected; episode profile disabled after failed live validation; $.12 remains | Authorized live validation and measured accuracy/cost/speed |
