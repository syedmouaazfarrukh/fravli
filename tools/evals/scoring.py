"""Count explicitly adjudicated matches; never infer gold labels or semantics."""
from __future__ import annotations

from collections import Counter
from statistics import median
from typing import Any


def _index(rows: list[dict], key: str) -> dict[str, dict]:
    result = {}
    for row in rows:
        identifier = row.get(key)
        if not isinstance(identifier, str) or not identifier or identifier in result:
            raise ValueError(f"Missing or duplicate {key}")
        result[identifier] = row
    return result


def _time(row: dict, key: str) -> int | None:
    value = row.get(key)
    if value is not None and (type(value) is not int or value < 0):
        raise ValueError(f"{key} must be a nonnegative integer or null")
    return value


def onset_error(prediction: dict, note: dict) -> int | None:
    point, start, end = (_time(prediction, "start_ms"), _time(note, "start_ms"), _time(note, "end_ms"))
    if point is None or start is None:
        return None
    end = start if end is None else end
    if end < start:
        raise ValueError("Reference interval ends before it starts")
    return max(start - point, point - end, 0)


def timing_eligible(prediction: dict, note: dict, tolerance_ms: int) -> bool:
    start = _time(note, "start_ms")
    if start is None:
        return False  # Untimed references are reported separately, never quietly timed.
    p_start, p_end = _time(prediction, "start_ms"), _time(prediction, "end_ms")
    if p_start is None:
        return False
    p_end = p_start if p_end is None else p_end
    end = _time(note, "end_ms")
    end = start if end is None else end
    if p_end < p_start or end < start:
        raise ValueError("Interval ends before it starts")
    precision = _time(note, "annotation_time_precision_ms") or 0
    allowed = max(tolerance_ms, precision)
    if end == start:
        # A very broad prediction interval cannot claim every point it covers.
        return abs(p_start - start) <= allowed
    return p_start <= end + precision and p_end >= start - precision


def maximum_matching(edges: dict[str, list[str]]) -> dict[str, str]:
    """Maximum cardinality bipartite matching; stable ordering makes reruns reproducible."""
    note_to_prediction: dict[str, str] = {}

    def augment(prediction: str, visited: set[str]) -> bool:
        for note in sorted(edges[prediction]):
            if note in visited:
                continue
            visited.add(note)
            if note not in note_to_prediction or augment(note_to_prediction[note], visited):
                note_to_prediction[note] = prediction
                return True
        return False

    for prediction in sorted(edges):
        augment(prediction, set())
    return {prediction: note for note, prediction in note_to_prediction.items()}


def score(predictions: list[dict], notes: list[dict], adjudication: dict, tolerance_ms: int = 1000) -> dict[str, Any]:
    if type(tolerance_ms) is not int or tolerance_ms < 0:
        raise ValueError("tolerance_ms must be nonnegative")
    p, g = _index(predictions, "id"), _index(notes, "note_id")
    # IDs are scoped to one episode. The CLI verifies the chosen episode before scoring.
    episode_ids = {row["episode_id"] for row in notes if row.get("episode_id")}
    if len(episode_ids) > 1:
        raise ValueError("Score one episode at a time; pool raw counts separately")
    for row in predictions + notes:
        start, end = _time(row, "start_ms"), _time(row, "end_ms")
        if start is not None and end is not None and end < start:
            raise ValueError("Interval ends before it starts")
    edges: dict[str, list[str]] = {identifier: [] for identifier in p}
    semantic_edges: dict[str, list[str]] = {identifier: [] for identifier in p}
    for pair in adjudication.get("pairs", []):
        pid, nid = pair["prediction_id"], pair["note_id"]
        if pid not in p or nid not in g:
            raise ValueError("Adjudication references an unknown prediction or note")
        if pair.get("same_defect") is not True:
            continue
        if not str(pair.get("rationale", "")).strip():
            raise ValueError("Human semantic decisions require a rationale")
        semantic_edges[pid].append(nid)
        # A human must confirm event localization; overlap alone is insufficient.
        if pair.get("localized") is True and timing_eligible(p[pid], g[nid], tolerance_ms):
            edges[pid].append(nid)
    matches = maximum_matching(edges)
    semantic_matches = maximum_matching(semantic_edges)
    classes = adjudication.get("classifications", {})
    permitted = {"additional", "false", "duplicate", "unresolved"}
    for pid, classification in classes.items():
        if pid not in p or classification not in permitted:
            raise ValueError("Invalid prediction classification")
        if pid in matches:
            raise ValueError("A matched prediction cannot also have an unmatched classification")
    counts = Counter(classes.get(pid, "unresolved") for pid in p if pid not in matches)
    G, P, M = len(g), len(p), len(matches)
    A, F, D, U = (counts[key] for key in ("additional", "false", "duplicate", "unresolved"))
    assert P == M + A + F + D + U
    ratio = lambda numerator, denominator: numerator / denominator if denominator else None
    errors = [onset_error(p[pid], g[nid]) for pid, nid in semantic_matches.items()]
    known_errors = [error for error in errors if error is not None]
    severity = [(p[pid].get("severity"), g[nid]["severity"]) for pid, nid in matches.items() if g[nid].get("severity") is not None]
    return {
        "counts": {"G": G, "P": P, "M": M, "A": A, "F": F, "D": D, "U": U, "misses": G - M},
        "metrics": {
            "reference_recall": ratio(M, G), "reference_precision": ratio(M, P),
            "semantic_reference_recall": ratio(len(semantic_matches), G),
            "adjudicated_actionable_precision": ratio(M + A, P - U),
            "incorrect_share": ratio(F, P - U), "duplicate_share": ratio(D, P - U),
            "nonactionable_or_duplicate_share": ratio(F + D, P - U),
            "adjudication_coverage": ratio(P - U, P),
            "severity_agreement": ratio(sum(left == right for left, right in severity), len(severity)),
        },
        "matches": [{"prediction_id": pid, "note_id": nid, "onset_error_ms": onset_error(p[pid], g[nid])} for pid, nid in sorted(matches.items())],
        "semantic_only_matches": [{"prediction_id": pid, "note_id": nid, "onset_error_ms": onset_error(p[pid], g[nid])} for pid, nid in sorted(semantic_matches.items()) if pid not in matches],
        "timing": {"semantic_matches": len(semantic_matches), "timed_semantic_matches": len(known_errors), "raw_onset_errors_ms": known_errors, "within_tolerance_rate": ratio(sum(timing_eligible(p[pid], g[nid], tolerance_ms) for pid, nid in semantic_matches.items() if onset_error(p[pid], g[nid]) is not None), len(known_errors)), "median_onset_error_ms": median(known_errors) if known_errors else None, "max_onset_error_ms": max(known_errors) if known_errors else None},
        "untimed_reference_ids": sorted(nid for nid, note in g.items() if note.get("start_ms") is None),
        "category_confusions": [{"prediction_id": pid, "note_id": nid, "predicted": p[pid].get("category"), "reference": g[nid].get("category")} for pid, nid in sorted(matches.items()) if p[pid].get("category") != g[nid].get("category")],
        "policy": {"tolerance_ms": tolerance_ms, "semantic_authority": "explicit human adjudication", "unclassified_predictions": "unresolved", "zero_denominators": None},
    }
