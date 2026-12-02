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


def semantic_assignment(edges: dict[str, list[str]], timed_edges: dict[str, list[str]]) -> dict[str, str]:
    """Maximize semantic hits, then timed hits, with reproducible sorted-ID ties.

    Unit-capacity min-cost flow: a mistimed semantic edge costs one; a timed
    semantic edge costs zero. Continue augmenting even when the path costs more
    than zero so timing can never take priority over semantic cardinality.
    Residual reverse edges allow earlier choices to be reassigned.
    """
    predictions = sorted(edges)
    notes = sorted({note for targets in edges.values() for note in targets})
    source, sink = 0, len(predictions) + len(notes) + 1
    graph: list[list[list[int]]] = [[] for _ in range(sink + 1)]

    def add(left: int, right: int, cost: int) -> list[int]:
        edge = [right, len(graph[right]), 1, cost]
        graph[left].append(edge)
        graph[right].append([left, len(graph[left]) - 1, 0, -cost])
        return edge

    note_nodes = {note: len(predictions) + index + 1 for index, note in enumerate(notes)}
    assignment_edges = {}
    for index, prediction in enumerate(predictions, 1):
        add(source, index, 0)
        preferred = set(timed_edges.get(prediction, []))
        for note in sorted(set(edges[prediction])):
            assignment_edges[prediction, note] = add(index, note_nodes[note], int(note not in preferred))
    for node in note_nodes.values():
        add(node, sink, 0)

    while True:
        distances = [float("inf")] * len(graph)
        previous: list[tuple[int, int] | None] = [None] * len(graph)
        distances[source] = 0
        # Bellman-Ford handles the negative reverse edges. Strict relaxation
        # and sorted graph construction provide input-order-independent ties.
        for _ in range(len(graph) - 1):
            changed = False
            for left, targets in enumerate(graph):
                for index, (right, _, capacity, cost) in enumerate(targets):
                    candidate = distances[left] + cost
                    if capacity and candidate < distances[right]:
                        distances[right] = candidate
                        previous[right] = (left, index)
                        changed = True
            if not changed:
                break
        if previous[sink] is None:
            break
        node = sink
        while node != source:
            left, index = previous[node]
            edge = graph[left][index]
            edge[2] -= 1
            graph[node][edge[1]][2] += 1
            node = left
    return {prediction: note for (prediction, note), edge in assignment_edges.items() if edge[2] == 0}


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
    semantic_matches = semantic_assignment(semantic_edges, edges)
    timed_matches = {pid: nid for pid, nid in semantic_matches.items() if nid in edges[pid]}
    classes = adjudication.get("classifications", {})
    permitted = {"additional", "false", "duplicate", "unresolved"}
    for pid, classification in classes.items():
        if pid not in p or classification not in permitted:
            raise ValueError("Invalid prediction classification")
        if pid in semantic_matches:
            raise ValueError("A matched prediction cannot also have an unmatched classification")
    counts = Counter(classes.get(pid, "unresolved") for pid in p if pid not in semantic_matches)
    G, P, S, T = len(g), len(p), len(semantic_matches), len(timed_matches)
    A, F, D, U = (counts[key] for key in ("additional", "false", "duplicate", "unresolved"))
    assert P == S + A + F + D + U
    ratio = lambda numerator, denominator: numerator / denominator if denominator else None
    errors = [onset_error(p[pid], g[nid]) for pid, nid in semantic_matches.items()]
    known_errors = [error for error in errors if error is not None]
    severity = [(p[pid].get("severity"), g[nid]["severity"]) for pid, nid in semantic_matches.items() if g[nid].get("severity") is not None]
    match_rows = [{"prediction_id": pid, "note_id": nid, "onset_error_ms": onset_error(p[pid], g[nid]), "timing_correct": pid in timed_matches} for pid, nid in sorted(semantic_matches.items())]
    return {
        "schema_version": 2,
        "counts": {"G": G, "P": P, "S": S, "T": T, "M": S, "A": A, "F": F, "D": D, "U": U, "misses": G - S},
        "metrics": {
            "reference_recall": ratio(S, G), "reference_precision": ratio(S, P),
            "semantic_reference_recall": ratio(S, G),
            "timed_reference_recall": ratio(T, G),
            "adjudicated_actionable_precision": ratio(S + A, P - U),
            "incorrect_share": ratio(F, P - U), "duplicate_share": ratio(D, P - U),
            "nonactionable_or_duplicate_share": ratio(F + D, P - U),
            "adjudication_coverage": ratio(P - U, P),
            "severity_agreement": ratio(sum(left == right for left, right in severity), len(severity)),
        },
        "matches": match_rows,
        "timed_matches": [row for row in match_rows if row["timing_correct"]],
        "semantic_only_matches": [row for row in match_rows if not row["timing_correct"]],
        "timing": {"semantic_matches": S, "timed_semantic_matches": len(known_errors), "correctly_localized_matches": T, "correct_localization_rate": ratio(T, len(known_errors)), "raw_onset_errors_ms": known_errors, "within_tolerance_rate": ratio(sum(timing_eligible(p[pid], g[nid], tolerance_ms) for pid, nid in semantic_matches.items() if onset_error(p[pid], g[nid]) is not None), len(known_errors)), "median_onset_error_ms": median(known_errors) if known_errors else None, "max_onset_error_ms": max(known_errors) if known_errors else None},
        "untimed_reference_ids": sorted(nid for nid, note in g.items() if note.get("start_ms") is None),
        "category_confusions": [{"prediction_id": pid, "note_id": nid, "predicted": p[pid].get("category"), "reference": g[nid].get("category")} for pid, nid in sorted(semantic_matches.items()) if p[pid].get("category") != g[nid].get("category")],
        "policy": {"version": 2, "assignment": "maximum semantic cardinality, then maximum timed cardinality, then deterministic sorted-ID traversal", "count_partition": "P = S + A + F + D + U; T is a subset of S; M aliases S", "tolerance_ms": tolerance_ms, "semantic_authority": "explicit human adjudication", "unclassified_predictions": "unresolved", "zero_denominators": None},
    }
