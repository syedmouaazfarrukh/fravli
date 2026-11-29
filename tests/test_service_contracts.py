"""Pure contract checks: no database, model, video or network access."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services"))
from fastapi import HTTPException
from fravli.common import capability, validate_issues, verify_capability
from fravli.media_store import parse_range


class MediaRangeTests(unittest.TestCase):
    def test_normal_open_suffix_and_clamped_ranges(self):
        for header, expected in [(None, (0, 99, False)), ("bytes=1-10", (1, 10, True)), ("bytes=90-", (90, 99, True)), ("bytes=-10", (90, 99, True)), ("bytes=50-1000", (50, 99, True)), ("bytes=-1000", (0, 99, True))]:
            with self.subTest(header=header):
                self.assertEqual(parse_range(header, 100), expected)

    def test_invalid_ranges(self):
        for header in ["bytes=100-", "bytes=10-5", "bytes=-0", "bytes=-", "bytes=0-1,3-4", "items=0-1", "bytes=hello"]:
            with self.subTest(header=header), self.assertRaises(ValueError):
                parse_range(header, 100)


class CapabilityTests(unittest.TestCase):
    @patch.dict(os.environ, {"MEDIA_SIGNING_KEY": "a" * 64})
    def test_asset_operation_and_expiry_scope(self):
        with patch("fravli.common.time.time", return_value=100):
            token = capability("asset-a", ("read",), seconds=10, max_bytes=1024)
            self.assertEqual(verify_capability(token, "asset-a", "read")["max_bytes"], 1024)
            for asset, operation in [("asset-b", "read"), ("asset-a", "write")]:
                with self.assertRaises(HTTPException) as raised:
                    verify_capability(token, asset, operation)
                self.assertEqual(raised.exception.status_code, 403)
        with patch("fravli.common.time.time", return_value=110), self.assertRaises(HTTPException):
            verify_capability(token, "asset-a", "read")

    @patch.dict(os.environ, {"MEDIA_SIGNING_KEY": "a" * 64})
    def test_signature_tampering_and_malformed_tokens(self):
        token = capability("asset-a")
        for malformed in ["", "a", "a.b.c", token + "x", ".", "abc.def"]:
            with self.subTest(token=malformed), self.assertRaises(HTTPException) as raised:
                verify_capability(malformed, "asset-a", "read")
            self.assertEqual(raised.exception.status_code, 403)


class EvidenceContractTests(unittest.TestCase):
    def setUp(self):
        self.prepared = {"duration_ms": 10000, "evidence": [{"id": "a", "timestamp_ms": 1000}, {"id": "b", "timestamp_ms": 2000}]}
        self.issue = {"id": "p", "start_ms": 2000, "end_ms": 2100, "category": "visual_defect", "severity": "minor", "description": "[SIMULATED] Fixture marker for evidence inspection.", "evidence_ids": ["b"], "verification": "simulated"}

    def test_fixture_requires_explicit_simulation(self):
        self.assertEqual(validate_issues([self.issue], self.prepared, "fixture")[0]["verification"], "simulated")
        with self.assertRaises(ValueError):
            validate_issues([{**self.issue, "description": "The face changes unexpectedly."}], self.prepared, "fixture")

    def test_reject_out_of_bounds_missing_or_distant_evidence(self):
        invalid = [{"end_ms": 10001}, {"end_ms": 1000}, {"evidence_ids": ["absent"]}, {"start_ms": 8000, "end_ms": 8100}]
        for change in invalid:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_issues([{**self.issue, **change}], self.prepared, "fixture")

    def test_comparisons_need_two_distinct_moments(self):
        for references in [["b"], ["b", "b"]]:
            with self.subTest(references=references), self.assertRaises(ValueError):
                validate_issues([{**self.issue, "category": "continuity", "evidence_ids": references}], self.prepared, "fixture")
        self.assertEqual(len(validate_issues([{**self.issue, "category": "continuity", "evidence_ids": ["a", "b"]}], self.prepared, "fixture")), 1)

    def test_exact_duplicates_collapsed_and_live_cannot_claim_simulation(self):
        self.assertEqual(len(validate_issues([self.issue, self.issue], self.prepared, "fixture")), 1)
        with self.assertRaises(ValueError):
            validate_issues([self.issue], self.prepared, "live")


if __name__ == "__main__":
    unittest.main()
