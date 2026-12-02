import itertools
import random
import unittest

from tools.evals.scoring import maximum_matching, score, semantic_assignment


def prediction(identifier, start=1000, **extra):
    return {"id": identifier, "start_ms": start, "end_ms": start + 100, "category": "continuity", "severity": "minor", **extra}


def note(identifier, start=1000, **extra):
    return {"note_id": identifier, "start_ms": start, "end_ms": start, "category": "continuity", "severity": None, **extra}


def pair(pid, nid, **extra):
    return {"prediction_id": pid, "note_id": nid, "same_defect": True, "localized": True, "rationale": "Human checked the same prop disappearance.", **extra}


class ScoringTests(unittest.TestCase):
    def test_augmenting_path_beats_greedy_and_is_one_to_one(self):
        matched = maximum_matching({"p1": ["g1", "g2"], "p2": ["g1"]})
        self.assertEqual(matched, {"p1": "g2", "p2": "g1"})

    def test_duplicate_does_not_inflate_recall(self):
        result = score([prediction("p1"), prediction("p2")], [note("g1")], {"pairs": [pair("p1", "g1"), pair("p2", "g1")]})
        self.assertEqual(result["counts"]["M"], 1)
        self.assertEqual(result["counts"]["U"], 1)
        self.assertEqual(result["metrics"]["reference_precision"], 0.5)

    def test_count_partition_and_metrics(self):
        result = score([prediction(f"p{i}") for i in range(5)], [note("g")], {"pairs": [pair("p0", "g")], "classifications": {"p1": "additional", "p2": "false", "p3": "duplicate", "p4": "unresolved"}})
        self.assertEqual(result["counts"], {"G": 1, "P": 5, "S": 1, "T": 1, "M": 1, "A": 1, "F": 1, "D": 1, "U": 1, "misses": 0})
        self.assertEqual(result["metrics"]["adjudicated_actionable_precision"], 0.5)
        self.assertEqual(result["metrics"]["nonactionable_or_duplicate_share"], 0.5)

    def test_empty_denominators_are_null_not_perfect(self):
        result = score([], [], {})
        self.assertIsNone(result["metrics"]["reference_recall"])
        self.assertIsNone(result["metrics"]["reference_precision"])
        self.assertIsNone(result["metrics"]["severity_agreement"])

    def test_semantics_are_never_guessed_from_category_or_time(self):
        result = score([prediction("p")], [note("g")], {})
        self.assertEqual(result["counts"]["M"], 0)
        self.assertEqual(result["counts"]["U"], 1)

    def test_timing_miss_remains_visible(self):
        result = score([prediction("p", 5000)], [note("g")], {"pairs": [pair("p", "g")]})
        self.assertEqual(result["counts"]["T"], 0)
        self.assertEqual(result["counts"]["S"], 1)
        self.assertEqual(result["counts"]["U"], 0)
        self.assertEqual(result["metrics"]["reference_recall"], 1)
        self.assertEqual(result["metrics"]["incorrect_share"], 0)
        self.assertEqual(result["metrics"]["adjudicated_actionable_precision"], 1)
        self.assertEqual(result["semantic_only_matches"][0]["onset_error_ms"], 4000)

    def test_point_tolerance_boundary(self):
        inside = score([prediction("p", 2000)], [note("g")], {"pairs": [pair("p", "g")]})
        outside = score([prediction("p", 2001)], [note("g")], {"pairs": [pair("p", "g")]})
        self.assertEqual(inside["counts"]["T"], 1)
        self.assertEqual(outside["counts"]["T"], 0)

    def test_episode_wide_interval_does_not_match_point_by_overlap(self):
        result = score([prediction("p", 0, end_ms=120000)], [note("g", 60000)], {"pairs": [pair("p", "g")]})
        self.assertEqual(result["counts"]["T"], 0)

    def test_human_must_confirm_localized_event_for_range(self):
        result = score([prediction("p", 0, end_ms=120000)], [note("g", 50000, end_ms=60000)], {"pairs": [pair("p", "g", localized=False)]})
        self.assertEqual(result["counts"]["T"], 0)
        self.assertEqual(result["timing"]["correct_localization_rate"], 0)
        self.assertEqual(result["timing"]["within_tolerance_rate"], 1)

    def test_untimed_notes_are_retained(self):
        result = score([prediction("p")], [note("g", None)], {"pairs": [pair("p", "g")]})
        self.assertEqual(result["untimed_reference_ids"], ["g"])
        self.assertEqual(result["timing"]["semantic_matches"], 1)
        self.assertEqual(result["timing"]["timed_semantic_matches"], 0)

    def test_category_mismatch_is_not_automatic_semantic_rejection(self):
        result = score([prediction("p", category="visual_defect")], [note("g")], {"pairs": [pair("p", "g")]})
        self.assertEqual(result["counts"]["M"], 1)
        self.assertEqual(len(result["category_confusions"]), 1)

    def test_no_predictions_against_references_is_zero_recall_not_perfect_precision(self):
        result = score([], [note("g")], {})
        self.assertEqual(result["metrics"]["reference_recall"], 0)
        self.assertEqual(result["counts"]["misses"], 1)
        self.assertIsNone(result["metrics"]["incorrect_share"])
        self.assertIsNone(result["metrics"]["adjudicated_actionable_precision"])

    def test_one_assignment_prefers_timing_only_after_semantic_cardinality(self):
        edges = {"p1": ["g1", "g2"], "p2": ["g1"]}
        self.assertEqual(semantic_assignment(edges, {"p1": ["g1"]}), {"p1": "g2", "p2": "g1"})
        edges["p2"].append("g2")
        self.assertEqual(semantic_assignment(edges, {"p1": ["g1"], "p2": ["g2"]}), {"p1": "g1", "p2": "g2"})

    def test_timing_subset_cannot_choose_a_conflicting_semantic_assignment(self):
        result = score([prediction("p1"), prediction("p2", 10000)], [note("g1"), note("g2", 20000)],
                       {"pairs": [pair("p1", "g1"), pair("p1", "g2"), pair("p2", "g1")]})
        self.assertEqual(result["counts"]["S"], 2)
        self.assertEqual(result["counts"]["T"], 0)
        self.assertEqual(result["counts"]["U"], 0)
        self.assertEqual(result["timed_matches"], [])

    def test_assignment_matches_bruteforce_objective_and_is_order_independent(self):
        rng = random.Random(392)
        identifiers = ["p1", "p2", "p3"]
        targets = ["g1", "g2", "g3"]
        for _ in range(100):
            edges = {pid: [nid for nid in targets if rng.random() < 0.6] for pid in identifiers}
            timed = {pid: [nid for nid in edges[pid] if rng.random() < 0.5] for pid in identifiers}
            objectives = []
            for choice in itertools.product([None, *targets], repeat=3):
                chosen = [nid for nid in choice if nid is not None]
                if len(chosen) != len(set(chosen)) or any(nid is not None and nid not in edges[pid] for pid, nid in zip(identifiers, choice)):
                    continue
                objectives.append((len(chosen), sum(nid in timed[pid] for pid, nid in zip(identifiers, choice))))
            selected = semantic_assignment(edges, timed)
            self.assertEqual((len(selected), sum(nid in timed[pid] for pid, nid in selected.items())), max(objectives))
            self.assertEqual(selected, semantic_assignment({pid: list(reversed(edges[pid])) for pid in reversed(identifiers)}, timed))

    def test_semantically_matched_mistimed_prediction_cannot_also_be_false(self):
        with self.assertRaises(ValueError):
            score([prediction("p", 10000)], [note("g")], {"pairs": [pair("p", "g")], "classifications": {"p": "false"}})

    def test_invalid_or_ambiguous_inputs_fail_closed(self):
        cases = [
            ([prediction("p"), prediction("p")], [note("g")], {}),
            ([prediction("p")], [note("g")], {"pairs": [pair("missing", "g")]}),
            ([prediction("p")], [note("g")], {"pairs": [pair("p", "g", rationale="")]}),
            ([prediction("p")], [note("g")], {"pairs": [pair("p", "g")], "classifications": {"p": "false"}}),
            ([prediction("p", -1)], [note("g")], {}),
            ([prediction("p")], [note("g1", episode_id="a"), note("g2", episode_id="b")], {}),
        ]
        for args in cases:
            with self.subTest(args=args), self.assertRaises(ValueError):
                score(*args)


if __name__ == "__main__":
    unittest.main()
