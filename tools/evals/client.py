"""Small HTTP client shared by the API-only runner and integration checks."""
from __future__ import annotations

import mimetypes
import time
from pathlib import Path
from uuid import uuid4

import httpx

TERMINAL = {"partial", "completed", "failed", "cancelled"}


class ReviewClient:
    def __init__(self, base_url: str, timeout: float = 120, origin: str | None = None):
        self.base_url = base_url.rstrip("/")
        self.origin = (origin or self.base_url).rstrip("/")
        self.http = httpx.Client(base_url=self.base_url, timeout=timeout, follow_redirects=False, trust_env=False)
        try:
            response = self.http.get("/api/session")
            response.raise_for_status()
            self.csrf = response.json()["csrf_token"]
        except Exception:
            self.http.close()
            raise

    def close(self):
        self.http.close()

    def headers(self, **extra):
        return {"Origin": self.origin, "X-CSRF-Token": self.csrf, **extra}

    def upload(self, path: Path):
        with path.open("rb") as stream:
            response = self.http.post("/api/assets", files={"file": (path.name, stream, mimetypes.guess_type(path.name)[0] or "video/mp4")}, headers=self.headers())
        response.raise_for_status()
        return response.json()

    def start(self, asset_id: str, profile_id: str, key: str | None = None):
        response = self.http.post("/api/reviews", json={"asset_id": asset_id, "profile_id": profile_id}, headers=self.headers(**{"Idempotency-Key": key or str(uuid4())}))
        response.raise_for_status()
        return response.json()

    def wait(self, review_id: str, timeout: float = 180):
        deadline = time.monotonic() + timeout
        observed = []
        while time.monotonic() < deadline:
            response = self.http.get(f"/api/reviews/{review_id}")
            response.raise_for_status()
            review = response.json()
            state = {"status": review["status"], "stage": review.get("stage")}
            if not observed or observed[-1] != state:
                observed.append(state)
            if review["status"] in TERMINAL:
                return review, observed
            time.sleep(0.3)
        raise TimeoutError(f"Review did not reach a terminal state in {timeout}s")
