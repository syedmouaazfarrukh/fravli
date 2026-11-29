"""Runner checks use a failing client, never a model or private example data."""
import argparse
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.evals.__main__ import run


class RunnerTests(unittest.TestCase):
    def args(self, directory):
        video = directory / "owned-fixture.mp4"
        video.write_bytes(b"synthetic runner fixture, not decoded")
        manifest = directory / "manifest.json"
        manifest.write_text(json.dumps({"episodes": [{"episode_id": "owned_01", "path": video.name, "sha256": hashlib.sha256(video.read_bytes()).hexdigest(), "split": "development"}]}))
        return argparse.Namespace(manifest=manifest, profile="fixture", split="development", output=directory / "output", base_url="http://127.0.0.1:1", timeout=1, keep_media=False)

    def test_session_failure_remains_in_run_denominator(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = self.args(Path(temporary))
            with patch("tools.evals.__main__.ReviewClient", side_effect=ConnectionError("private details should not escape")), patch("builtins.print"):
                self.assertEqual(run(args), 1)
            summary = json.loads((args.output / "run.json").read_text())
            record = json.loads((args.output / "owned_01.json").read_text())
            self.assertEqual(summary["episodes"], [{"episode_id": "owned_01", "status": "runner_failed"}])
            self.assertEqual(record["error_type"], "ConnectionError")
            self.assertNotIn("private details", json.dumps(record))
            self.assertTrue(record["fixture"])

    def test_manifest_annotation_fields_rejected_before_submission(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = self.args(Path(temporary))
            data = json.loads(args.manifest.read_text())
            data["episodes"][0]["labels"] = "private-labels.jsonl"
            args.manifest.write_text(json.dumps(data))
            with patch("tools.evals.__main__.ReviewClient") as client, self.assertRaises(ValueError):
                run(args)
            client.assert_not_called()

    def test_hash_mismatch_rejected_before_submission(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = self.args(Path(temporary))
            (Path(temporary) / "owned-fixture.mp4").write_bytes(b"changed")
            with patch("tools.evals.__main__.ReviewClient") as client, self.assertRaises(ValueError):
                run(args)
            client.assert_not_called()

    def test_existing_output_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = self.args(Path(temporary))
            args.output.mkdir()
            with self.assertRaises(FileExistsError):
                run(args)


if __name__ == "__main__":
    unittest.main()
