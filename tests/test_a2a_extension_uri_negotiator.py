"""Unit tests for a2a-extension-uri-negotiator."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from a2a_extension_uri_negotiator import (
    A2AExtensionError,
    compute_fleet_compatibility,
    negotiate_a2a_extensions,
    parse_extension_uri,
)
from a2a_extension_uri_negotiator.cli import main as cli_main


class TestA2aExtensionUriNegotiator(unittest.TestCase):
    def test_parse_extension_uri_https_and_urn(self) -> None:
        p1 = parse_extension_uri("https://a2a.org/ext/trace/v1.2")
        self.assertEqual(p1.family_uri, "https://a2a.org/ext/trace")
        self.assertEqual(p1.version, (1, 2, 0))
        p2 = parse_extension_uri("urn:a2a:ext:audit@2.1.3")
        self.assertEqual(p2.family_uri, "urn:a2a:ext:audit")
        self.assertEqual(p2.version, (2, 1, 3))

    def test_rejects_insecure_or_malformed_uris(self) -> None:
        with self.assertRaises(A2AExtensionError):
            parse_extension_uri("http://a2a.org/ext/trace/v1")
        with self.assertRaises(A2AExtensionError):
            parse_extension_uri("https://a2a.org/ext/../secret#frag")

    def test_required_extension_enforced(self) -> None:
        card = {
            "name": "SecureAgent",
            "capabilities": {
                "extensions": [
                    {"uri": "https://a2a.org/ext/auth/v1.0", "required": True},
                    {"uri": "https://a2a.org/ext/metrics/v1.0", "required": False},
                ]
            },
        }
        fail = negotiate_a2a_extensions(card, ["https://a2a.org/ext/metrics/v1.0"])
        self.assertFalse(fail.compatible)
        self.assertEqual(fail.missing_required, ("https://a2a.org/ext/auth/v1.0",))

    def test_version_compatibility_same_major(self) -> None:
        card = {
            "name": "Worker",
            "capabilities": {"extensions": [{"uri": "https://a2a.org/ext/trace/v1.2", "required": True, "params": {"ttl": 30}}]},
        }
        ok = negotiate_a2a_extensions(card, ["https://a2a.org/ext/trace/v1.5"], client_params={"https://a2a.org/ext/trace/v1.5": {"ttl": 60}})
        self.assertTrue(ok.compatible)
        self.assertEqual(ok.resolved_params["https://a2a.org/ext/trace/v1.2"]["ttl"], 60)

        bad_major = negotiate_a2a_extensions(card, ["https://a2a.org/ext/trace/v2.0"])
        self.assertFalse(bad_major.compatible)
        self.assertEqual(len(bad_major.version_mismatches), 1)

    def test_fleet_compatibility_matrix(self) -> None:
        c1 = {"name": "A", "capabilities": {"extensions": [{"uri": "https://a2a.org/ext/trace/v1.0", "required": True}]}}
        c2 = {"name": "B", "capabilities": {"extensions": [{"uri": "https://a2a.org/ext/trace/v1.0", "required": True}, {"uri": "https://a2a.org/ext/pay/v1.0", "required": True}]}}
        report = compute_fleet_compatibility([c1, c2], ["https://a2a.org/ext/trace/v1.1"])
        self.assertEqual(report.common_families, ("https://a2a.org/ext/trace",))
        self.assertIn("B", report.incompatible_agents)

    def test_cli_demo_and_input(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["--demo"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["single_negotiation"]["compatible"])

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a2a.json"
            p.write_text(json.dumps({
                "agent_card": {"name": "X", "capabilities": {"extensions": [{"uri": "https://a2a.org/ext/a/v1.0", "required": True}]}},
                "client_extensions": ["https://a2a.org/ext/a/v1.0"],
            }), encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                rc2 = cli_main(["--input", str(p)])
            self.assertEqual(rc2, 0)
            self.assertTrue(json.loads(out.getvalue())["compatible"])
