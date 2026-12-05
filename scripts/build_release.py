#!/usr/bin/env python3
"""Materialize an image-only GCP Compose release without reading private .env files.

Requires PyYAML. This command never builds, pulls, launches or contacts a provider.
An optional JSON image lock maps EVERY service to an immutable sha256 image ID or
repository@sha256 digest. Local IDs require the corresponding images on the VM.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import re
import shutil

import yaml

ROOT = Path(__file__).resolve().parents[1]
SECRET_KEYS = {"GEMINI_API_KEY", "ANTHROPIC_API_KEY", "OPENROUTER_API_KEY"}
SHA256 = re.compile(r"^(?:[a-z0-9][a-z0-9./:_-]*@)?sha256:[a-f0-9]{64}$")


def materialize(source: dict, image_prefix: str, release: str, image_lock: dict | None = None):
    """Return deployment and public build metadata, preserving env placeholders."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9./:_-]*", image_prefix) or "@" in image_prefix:
        raise ValueError("image-prefix must be a Docker repository prefix")
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,127}", release) or release == "latest":
        raise ValueError("release must be a unique version tag, not latest")
    config = copy.deepcopy(source)
    config = {key: value for key, value in config.items() if not key.startswith("x-")}
    services = config["services"]
    services.pop("evals", None)  # Never ship private dataset/output mounts.
    builds = {}
    for name, service in services.items():
        build = service.pop("build", None)
        if build:
            # Preparation and serving use the same CPU-only speech image.
            image_service = "speech" if name == "speech-prepare" else name
            image = f"{image_prefix}/{image_service}:{release}"
            service["image"] = image
            if image_service not in builds:
                builds[image_service] = {"image": image, "platform": "linux/amd64", **build}
        service["platform"] = "linux/amd64"
        service.pop("ports", None)
        service.pop("extra_hosts", None)
        if name != "ai-gateway" and SECRET_KEYS.intersection(service.get("environment", {})):
            raise ValueError("Provider credentials must only reach ai-gateway")

    services["api"]["environment"]["APP_ORIGIN"] = "https://${FRAVLI_HOST:?Set FRAVLI_HOST}"
    services["api"]["environment"]["COOKIE_SECURE"] = "true"
    # The cloud demo never reaches a laptop's optional local-model service.
    for service in services.values():
        environment = service.get("environment", {})
        if "ENABLE_OLLAMA" in environment:
            environment["ENABLE_OLLAMA"] = "false"
        environment.pop("OLLAMA_BASE_URL", None)
    gateway = services["gateway"]
    gateway["ports"] = ["80:80", "443:443"]
    gateway["environment"] = {
        "FRAVLI_HOST": "${FRAVLI_HOST:?Set FRAVLI_HOST}",
        "DEMO_USERNAME": "${DEMO_USERNAME:-foxelli}",
        "DEMO_PASSWORD_HASH": "${DEMO_PASSWORD_HASH:?Set a Caddy bcrypt hash}",
    }
    gateway["volumes"] = [
        "./config/Caddyfile:/etc/caddy/Caddyfile:ro",
        "./config/demo-access.caddy:/etc/caddy/demo-access.caddy:ro",
        "caddy-data:/data",
        "caddy-config:/config",
    ]
    config["volumes"].update({"caddy-data": None, "caddy-config": None})
    if image_lock is not None:
        if set(image_lock) != set(services):
            raise ValueError("Image lock must contain exactly every release service")
        for name, reference in image_lock.items():
            if not isinstance(reference, str) or not SHA256.fullmatch(reference):
                raise ValueError(f"Image lock for {name} must be a sha256 ID or repository digest")
            services[name]["image"] = reference
            services[name]["pull_policy"] = "never" if reference.startswith("sha256:") else "missing"
    return config, builds


def write_release(source: Path, destination: Path, image_prefix: str, release: str,
                  image_lock: Path | None = None, public_studio: bool = False):
    if (destination.parent / "config/Caddyfile").resolve() == (ROOT / "config/Caddyfile").resolve():
        raise ValueError("Choose a dedicated release directory; local configuration must remain untouched")
    config, builds = materialize(
        yaml.safe_load(source.read_text()), image_prefix, release,
        json.loads(image_lock.read_text()) if image_lock else None,
    )
    if public_studio:
        config["services"]["gateway"]["environment"].pop("DEMO_USERNAME")
        config["services"]["gateway"]["environment"].pop("DEMO_PASSWORD_HASH")
    destination.parent.mkdir(parents=True, exist_ok=True)
    config_dir = destination.parent / "config"
    config_dir.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "config/Caddyfile.gcp", config_dir / "Caddyfile")
    access = "(demo_access) {\n"
    if not public_studio:
        access += "    basic_auth {\n        {$DEMO_USERNAME} {$DEMO_PASSWORD_HASH}\n    }\n"
    access += "}\n"
    (config_dir / "demo-access.caddy").write_text(access)
    destination.write_text(yaml.safe_dump(config, sort_keys=False))
    (destination.parent / "image-builds.json").write_text(json.dumps(builds, indent=2) + "\n")
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "compose.yaml")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--image-prefix", required=True, help="e.g. fravli or REGION-docker.pkg.dev/PROJECT/REPO")
    parser.add_argument("--release", required=True, help="Unique source commit/release identifier")
    parser.add_argument("--image-lock", type=Path, help="Service to immutable image reference JSON")
    parser.add_argument("--public-studio", action="store_true", help="Explicitly remove demo access gate")
    args = parser.parse_args()
    try:
        write_release(args.source, args.output, args.image_prefix, args.release,
                      args.image_lock, args.public_studio)
    except (ValueError, KeyError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    print("Wrote image-only Compose release and build manifest; no secrets were read or expanded.")


if __name__ == "__main__":
    main()
