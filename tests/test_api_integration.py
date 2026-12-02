"""Real-stack checks. Run only against this project's local fixture deployment."""
import os
import time
import unittest
from pathlib import Path
from uuid import uuid4

from tools.evals.client import ReviewClient

BASE_URL = os.environ.get("FRAVLI_BASE_URL", "http://localhost:18730")
VIDEO = os.environ.get("FRAVLI_TEST_VIDEO")


@unittest.skipUnless(VIDEO, "Set FRAVLI_TEST_VIDEO to an owned synthetic MP4 to run real-stack tests")
class ApiIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.owner = ReviewClient(BASE_URL)
        self.other = ReviewClient(BASE_URL)
        self.assets = []

    def tearDown(self):
        for asset in self.assets:
            self.owner.http.delete(f"/api/assets/{asset}", headers=self.owner.headers())
        self.owner.close()
        self.other.close()

    def upload(self):
        result = self.owner.upload(Path(VIDEO))
        self.assets.append(result["id"])
        return result["id"]

    def test_demo_allowance_requires_session_and_exposes_no_provider_balance(self):
        import httpx
        from decimal import Decimal
        with httpx.Client(base_url=BASE_URL,trust_env=False) as anonymous:
            self.assertEqual(anonymous.get('/api/demo-budget').status_code,401)
        response=self.owner.http.get('/api/demo-budget')
        self.assertEqual(response.status_code,200)
        result=response.json()
        self.assertIn(result['status'],{'available','exhausted','expired'})
        for field in ('limit_usd','remaining_usd','held_usd','allocated_usd'):
            self.assertIsInstance(result[field],str)
            self.assertGreaterEqual(Decimal(result[field]),0)
        self.assertNotIn('key_limit',result)
        self.assertNotIn('provider_balance',result)

    def test_fixture_pipeline_publishes_real_evidence_without_claiming_ai(self):
        asset = self.upload()
        review = self.owner.start(asset, "fixture")
        final, observed = self.owner.wait(review["id"])
        self.assertEqual(final["status"], "partial", final)
        self.assertEqual(final["mode"], "fixture")
        self.assertTrue(observed)
        response = self.owner.http.get(f"/api/reviews/{review['id']}/issues")
        self.assertEqual(response.status_code, 200)
        issues = response.json()["issues"]
        self.assertTrue(issues)
        for issue in issues:
            self.assertEqual(issue["verification"], "simulated")
            self.assertTrue(issue["description"].startswith("[SIMULATED]"))
            self.assertGreaterEqual(issue["start_ms"], 0)
            self.assertGreaterEqual(issue["end_ms"], issue["start_ms"])
            self.assertTrue(issue["evidence_ids"])
            for evidence_id in issue["evidence_ids"]:
                evidence = self.owner.http.get(f"/api/evidence/{evidence_id}")
                self.assertEqual(evidence.status_code, 200)
                self.assertGreater(len(evidence.content), 100)
                self.assertTrue(evidence.headers["content-type"].startswith("image/"))
                foreign = self.other.http.get(f"/api/evidence/{evidence_id}")
                self.assertEqual(foreign.status_code, 404)

    def test_csrf_and_origin_required(self):
        asset = self.upload()
        payload = {"asset_id": asset, "profile_id": "fixture"}
        headers = {"Idempotency-Key": str(uuid4()), "Origin": BASE_URL}
        response = self.owner.http.post("/api/reviews", json=payload, headers=headers)
        self.assertEqual(response.status_code, 403)
        response = self.owner.http.post("/api/reviews", json=payload, headers=self.owner.headers(**{"Idempotency-Key": str(uuid4()), "Origin": "https://attacker.invalid"}))
        self.assertEqual(response.status_code, 403)
        response = self.owner.http.delete(f"/api/assets/{asset}", headers={"Origin": BASE_URL, "X-CSRF-Token": self.other.csrf})
        self.assertEqual(response.status_code, 403)

    def test_session_isolation_for_assets_reviews_and_writes(self):
        asset = self.upload()
        review = self.owner.start(asset, "fixture")
        for path in (f"/api/assets/{asset}/media", f"/api/reviews/{review['id']}", f"/api/reviews/{review['id']}/issues"):
            self.assertEqual(self.other.http.get(path).status_code, 404, path)
        self.assertEqual(self.other.http.delete(f"/api/assets/{asset}", headers=self.other.headers()).status_code, 404)
        response = self.other.http.post(f"/api/reviews/{review['id']}/cancel", headers=self.other.headers())
        self.assertEqual(response.status_code, 404)
        response = self.other.http.post("/api/reviews", json={"asset_id": asset, "profile_id": "fixture"}, headers=self.other.headers(**{"Idempotency-Key": str(uuid4())}))
        self.assertEqual(response.status_code, 404)

    def test_idempotency_replay_and_conflict(self):
        first, second = self.upload(), self.upload()
        key = str(uuid4())
        review = self.owner.start(first, "fixture", key)
        replay = self.owner.start(first, "fixture", key)
        self.assertEqual(review["id"], replay["id"])
        response = self.owner.http.post("/api/reviews", json={"asset_id": second, "profile_id": "fixture"}, headers=self.owner.headers(**{"Idempotency-Key": key}))
        self.assertEqual(response.status_code, 409)

    def test_media_range_bytes_suffix_and_unsatisfiable(self):
        asset = self.upload()
        review = self.owner.start(asset, "fixture")
        final, _ = self.owner.wait(review["id"])
        self.assertEqual(final["status"], "partial", final)
        full = self.owner.http.get(f"/api/assets/{asset}/media")
        self.assertEqual(full.status_code, 200)
        expected = full.content  # Playback is an aligned MP4 proxy, not necessarily source bytes.
        self.assertGreater(len(expected), 64)
        self.assertEqual(full.headers["content-type"], "video/mp4")
        for value, fragment, content_range in (
            ("bytes=0-31", expected[:32], f"bytes 0-31/{len(expected)}"),
            ("bytes=-16", expected[-16:], f"bytes {len(expected)-16}-{len(expected)-1}/{len(expected)}"),
            ("bytes=32-", expected[32:], f"bytes 32-{len(expected)-1}/{len(expected)}"),
        ):
            response = self.owner.http.get(f"/api/assets/{asset}/media", headers={"Range": value})
            self.assertEqual(response.status_code, 206)
            self.assertEqual(response.content, fragment)
            self.assertEqual(response.headers.get("content-range"), content_range)
            self.assertEqual(int(response.headers["content-length"]), len(fragment))
        response = self.owner.http.get(f"/api/assets/{asset}/media", headers={"Range": f"bytes={len(expected)}-"})
        self.assertEqual(response.status_code, 416)
        self.assertEqual(response.headers.get("content-range"), f"bytes */{len(expected)}")

    def test_reject_invalid_upload_and_unconfigured_provider(self):
        response = self.owner.http.post("/api/assets", files={"file": ("not-video.mp4", b"this is not video", "video/mp4")}, headers=self.owner.headers())
        self.assertEqual(response.status_code, 415)
        asset = self.upload()
        response = self.owner.http.post("/api/reviews", json={"asset_id": asset, "profile_id": "unconfigured-cloud-provider"}, headers=self.owner.headers(**{"Idempotency-Key": str(uuid4())}))
        self.assertIn(response.status_code, (400, 422))

    def test_delete_revokes_media_and_review_access(self):
        asset = self.upload()
        review = self.owner.start(asset, "fixture")
        response = self.owner.http.delete(f"/api/assets/{asset}", headers=self.owner.headers())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "deleted")
        self.assertEqual(self.owner.http.get(f"/api/assets/{asset}/media").status_code, 404)
        self.assertEqual(self.owner.http.get(f"/api/reviews/{review['id']}").status_code, 404)
        self.assets.remove(asset)

    def test_cancel_is_terminal_and_cannot_publish_late_findings(self):
        asset = self.upload()
        review = self.owner.start(asset, "fixture")
        response = self.owner.http.post(f"/api/reviews/{review['id']}/cancel", headers=self.owner.headers())
        self.assertEqual(response.status_code, 200)
        final, _ = self.owner.wait(review["id"])
        # A completed result may win a legitimate cancellation race; do not silently accept it.
        self.assertEqual(final["status"], "cancelled", final)
        time.sleep(2)  # Allow pending outbox publication to attempt delivery.
        self.assertEqual(self.owner.http.get(f"/api/reviews/{review['id']}").json()["status"], "cancelled")
        self.assertEqual(self.owner.http.get(f"/api/reviews/{review['id']}/issues").json()["issues"], [])


if __name__ == "__main__":
    unittest.main()
