"""Exercise the HTTP provider boundary with all external activity patched out."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services"))
from fastapi.testclient import TestClient
from fravli.ai_gateway import app, choose_evidence


class AiBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {"INTERNAL_AI_TOKEN": "a" * 64, "ENABLE_LIVE_AI": "false"})
        self.environment.start()
        self.client = TestClient(app)
        self.body = {"stage_id": "stage", "review_id": "review", "asset_id": "asset", "worker": "worker", "fence": 1, "profile_id": "fixture", "media_token": "unused", "prepared": {"duration_ms": 5000, "evidence": [{"id": "frame", "key": "asset/frame.jpg", "timestamp_ms": 2000}]}}
        self.headers = {"Authorization": "Bearer " + "a" * 64}

    def tearDown(self):
        self.client.close()
        self.environment.stop()

    def test_fixture_never_reserves_spend_or_fetches_media_or_calls_provider(self):
        with patch("fravli.ai_gateway.rpc") as rpc, patch("fravli.ai_gateway.gather") as gather, patch("fravli.ai_gateway.gemini") as gemini, patch("fravli.ai_gateway.ollama") as ollama:
            response = self.client.post("/v1/analyze", json=self.body, headers=self.headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["usage"]["provider_calls"], 0)
            self.assertEqual(response.json()["issues"][0]["verification"], "simulated")
            for operation in (rpc, gather, gemini, ollama):
                operation.assert_not_called()

    def test_live_disabled_fails_before_any_external_activity(self):
        with patch("fravli.ai_gateway.rpc") as rpc, patch("fravli.ai_gateway.gather") as gather:
            response = self.client.post("/v1/analyze", json={**self.body, "profile_id": "gemini-frames"}, headers=self.headers)
            self.assertEqual(response.status_code, 422)
            rpc.assert_not_called()
            gather.assert_not_called()

    def test_internal_auth_required_even_for_fixture(self):
        response = self.client.post("/v1/analyze", json=self.body)
        self.assertEqual(response.status_code, 401)

    def test_unknown_fields_rejected_at_boundary(self):
        response = self.client.post("/v1/analyze", json={**self.body, "provider_url": "https://untrusted.invalid"}, headers=self.headers)
        self.assertEqual(response.status_code, 422)

    def test_selection_is_bounded_and_keeps_first_last(self):
        evidence = [{"id": str(i)} for i in range(100)]
        chosen = choose_evidence(evidence, 24)
        self.assertEqual(len(chosen), 24)
        self.assertEqual(chosen[0], evidence[0])
        self.assertEqual(chosen[-1], evidence[-1])
        self.assertEqual(len({item["id"] for item in chosen}), 24)


if __name__ == "__main__":
    unittest.main()
