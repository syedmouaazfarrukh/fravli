"""Production topology and release immutability; no Docker or network required."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_release", ROOT / "scripts/build_release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseConfigTests(unittest.TestCase):
    def setUp(self):
        self.source = yaml.safe_load((ROOT / "compose.yaml").read_text())
        self.config, self.builds = release.materialize(self.source, "fravli", "abc123")

    def test_only_tls_gateway_publishes_ports_and_private_networks_remain(self):
        services = self.config["services"]
        self.assertEqual({name for name, svc in services.items() if svc.get("ports")}, {"gateway"})
        self.assertEqual(services["gateway"]["ports"], ["80:80", "443:443"])
        for network in ("data", "media", "inference", "control", "speech", "edge"):
            self.assertTrue(self.config["networks"][network]["internal"])
        self.assertNotIn("evals", services)
        for service in services.values():
            self.assertNotIn("build", service)
            self.assertEqual(service["platform"], "linux/amd64")
            self.assertNotIn("extra_hosts", service)

    def test_credentials_cookies_persistence_and_no_private_local_mounts(self):
        services = self.config["services"]
        for name, service in services.items():
            keys = release.SECRET_KEYS.intersection(service.get("environment", {}))
            if name == "ai-gateway":
                self.assertEqual(keys, release.SECRET_KEYS)
            else:
                self.assertFalse(keys)
            for volume in service.get("volumes", []):
                if volume.startswith("."):
                    self.assertEqual(name, "gateway")
                    self.assertTrue(volume.startswith("./config/"))
        self.assertEqual(services["api"]["environment"]["COOKIE_SECURE"], "true")
        self.assertEqual(services["api"]["environment"]["APP_ORIGIN"], "https://${FRAVLI_HOST:?Set FRAVLI_HOST}")
        self.assertTrue({"database", "media", "speech-models", "caddy-data", "caddy-config"}.issubset(self.config["volumes"]))
        self.assertEqual(services["speech-prepare"]["image"], services["speech"]["image"])
        self.assertEqual(self.source["services"]["gateway"]["ports"], ['127.0.0.1:${FRAVLI_HTTP_PORT:-18730}:8080'])

    def test_full_immutable_lock_required_no_mutable_tags(self):
        ids = {name: "sha256:" + "a" * 64 for name in self.config["services"]}
        config, _ = release.materialize(self.source, "fravli", "abc123", ids)
        for service in config["services"].values():
            self.assertEqual(service["pull_policy"], "never")
        for bad in [{}, {**ids, "api": "fravli/api:latest"}, {**ids, "api": "sha256:abc"}]:
            with self.assertRaises(ValueError):
                release.materialize(self.source, "fravli", "abc123", bad)
        digest = {name: "registry.example/fravli@sha256:" + "a" * 64 for name in ids}
        config, _ = release.materialize(self.source, "fravli", "abc123", digest)
        self.assertEqual(config["services"]["api"]["pull_policy"], "missing")
        with self.assertRaises(ValueError):
            release.materialize(self.source, "fravli", "latest")

    def test_materialization_keeps_placeholders_without_reading_env(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "compose.gcp.yaml"
            with patch.dict(os.environ, {"OPENROUTER_API_KEY": "DO-NOT-LEAK", "POSTGRES_PASSWORD": "ALSO-PRIVATE"}):
                release.write_release(ROOT / "compose.yaml", destination, "fravli", "abc123")
            result = destination.read_text()
            self.assertNotIn("DO-NOT-LEAK", result)
            self.assertNotIn("ALSO-PRIVATE", result)
            self.assertIn("${OPENROUTER_API_KEY:-}", result)
            self.assertIn("basic_auth", (Path(directory) / "config/demo-access.caddy").read_text())
            self.assertEqual(json.loads((Path(directory) / "image-builds.json").read_text()), self.builds)
            release.write_release(ROOT / "compose.yaml", destination, "fravli", "abc123", public_studio=True)
            self.assertNotIn("basic_auth", (Path(directory) / "config/demo-access.caddy").read_text())
            self.assertNotIn("DEMO_PASSWORD_HASH", destination.read_text())

    def test_local_configuration_cannot_be_overwritten(self):
        with self.assertRaises(ValueError):
            release.write_release(ROOT / "compose.yaml", ROOT / "compose.gcp.yaml", "fravli", "abc123")

    def test_caddy_protects_api_and_studio_preserves_routes(self):
        caddy = (ROOT / "config/Caddyfile.gcp").read_text()
        self.assertNotIn("auto_https off", caddy)
        self.assertEqual(caddy.count("import demo_access"), 2)
        self.assertIn("@api path /api /api/*", caddy)
        self.assertIn("@studio path /studio /studio/*", caddy)
        self.assertIn("reverse_proxy marketing:3000", caddy)
        self.assertIn("bind 127.0.0.1", caddy)
        self.assertEqual(caddy.count("header_up -Authorization"), 2)


if __name__ == "__main__":
    unittest.main()
