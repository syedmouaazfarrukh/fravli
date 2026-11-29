"""Run through the product API; score separately with private, human-adjudicated labels."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from .client import ReviewClient
from .scoring import score


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path: Path, value):
    # Refuse accidental overwrite of a previous experiment.
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")


def run(args):
    manifest_path = args.manifest.resolve()
    manifest = json.loads(manifest_path.read_text())
    if set(manifest) != {"episodes"} or not isinstance(manifest["episodes"], list):
        raise ValueError("Run manifest must contain only episodes, never annotations")
    selected, seen = [], set()
    for episode in manifest["episodes"]:
        if set(episode) != {"episode_id", "path", "sha256", "split"}:
            raise ValueError("Each run episode requires only episode_id/path/sha256/split; no labels")
        eid = episode["episode_id"]
        if not isinstance(eid, str) or not eid or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in eid) or eid in seen:
            raise ValueError("Episode IDs must be unique safe anonymous identifiers")
        seen.add(eid)
        if episode["split"] == args.split:
            path = (manifest_path.parent / episode["path"]).resolve()
            if digest(path) != episode["sha256"]:
                raise ValueError(f"Source hash mismatch for {eid}")
            selected.append((episode, path))
    if not selected:
        raise ValueError("Requested split has no episodes")
    args.output.mkdir(parents=True, exist_ok=False)
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    client = None
    results = []
    try:
        for episode, path in selected:
            started = time.monotonic()
            record = {"episode_id": episode["episode_id"], "source_sha256": episode["sha256"], "split": args.split, "profile_id": args.profile, "fixture": args.profile == "fixture", "started_at": datetime.now(timezone.utc).isoformat()}
            asset_id = None
            try:
                if client is None:
                    client = ReviewClient(args.base_url, origin=getattr(args, "origin", None))
                asset = client.upload(path)
                asset_id = asset["id"]
                review = client.start(asset_id, args.profile)
                final, observed = client.wait(review["id"], args.timeout)
                response = client.http.get(f"/api/reviews/{review['id']}/issues")
                response.raise_for_status()
                record.update({"review": final, "observed_states": observed, "predictions": response.json()["issues"], "status": final["status"]})
            except Exception as error:
                # Keep failures in the run denominator; error details may contain private provider data.
                record.update({"status": "runner_failed", "error_type": type(error).__name__, "predictions": []})
            finally:
                if asset_id and client is not None and not args.keep_media:
                    try:
                        deletion = client.http.delete(f"/api/assets/{asset_id}", headers=client.headers())
                        record["media_cleanup_requested"] = deletion.is_success
                    except Exception:
                        record["media_cleanup_requested"] = False
            record["wall_seconds_including_upload_and_polling"] = round(time.monotonic() - started, 3)
            write_json(args.output / f"{episode['episode_id']}.json", record)
            results.append({"episode_id": episode["episode_id"], "status": record["status"]})
    finally:
        if client is not None:
            client.close()
    write_json(args.output / "run.json", {"manifest_sha256": digest(manifest_path), "code_commit": commit, "profile_id": args.profile, "split": args.split, "episodes": results, "metrics_claim": "Fixture/replayed results are plumbing checks, never live accuracy or cost evidence."})
    print(json.dumps({"output": str(args.output), "episodes": results}, indent=2))
    return 1 if any(item["status"] in {"runner_failed", "failed", "cancelled"} for item in results) else 0


def scoring(args):
    record = json.loads(args.predictions.read_text())
    labels = [json.loads(line) for line in args.labels.read_text().splitlines() if line.strip()]
    labels = [row for row in labels if row.get("episode_id") == record["episode_id"]]
    if not labels and not args.allow_empty_labels:
        raise ValueError("No labels found for episode; use --allow-empty-labels only for a confirmed clean clip")
    adjudication = json.loads(args.adjudication.read_text())
    report = score(record["predictions"], labels, adjudication, args.tolerance_ms)
    report.update({"episode_id": record["episode_id"], "fixture": record.get("fixture", False), "review_status": record.get("status"), "predictions_sha256": digest(args.predictions), "labels_sha256": digest(args.labels), "adjudication_sha256": digest(args.adjudication)})
    write_json(args.output, report)
    print(json.dumps(report, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    runner = sub.add_parser("run", help="Submit a frozen split through the product API. Does not read gold labels.")
    runner.add_argument("--manifest", type=Path, required=True)
    runner.add_argument("--profile", required=True)
    runner.add_argument("--split", required=True)
    runner.add_argument("--output", type=Path, required=True, help="New private output directory; existing paths are refused")
    runner.add_argument("--base-url", default="http://localhost:18730")
    runner.add_argument("--origin", help="Configured browser origin when connecting through an internal Compose address")
    runner.add_argument("--timeout", type=float, default=300)
    runner.add_argument("--keep-media", action="store_true", help="Retain server assets for manual inspection; normal retention still applies")
    scorer = sub.add_parser("score", help="Offline scoring with explicit human semantic/localization judgments")
    scorer.add_argument("--predictions", type=Path, required=True, help="Per-episode JSON saved by run")
    scorer.add_argument("--labels", type=Path, required=True, help="Private JSONL reference notes")
    scorer.add_argument("--adjudication", type=Path, required=True)
    scorer.add_argument("--output", type=Path, required=True)
    scorer.add_argument("--tolerance-ms", type=int, default=1000)
    scorer.add_argument("--allow-empty-labels", action="store_true")
    args = parser.parse_args()
    return run(args) if args.command == "run" else scoring(args)


if __name__ == "__main__":
    raise SystemExit(main())
