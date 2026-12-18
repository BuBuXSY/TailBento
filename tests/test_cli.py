import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "tailbento.py"), *args],
                          capture_output=True, text=True, cwd=ROOT)


class TestCLI(unittest.TestCase):
    def test_path_and_redaction(self):
        r = cli("status", "--input", "examples/status.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["path_counts"], {"direct": 1, "peer-relay": 1, "derp": 1, "unknown": 3})
        for secret in ("hidden", "nodekey", "192.0.2", "example.test", "sin", "tok"):
            self.assertNotIn(secret, r.stdout)

    def test_probe_units_and_scope(self):
        r = cli("netcheck", "--input", "examples/netcheck.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertTrue(data["probe_to_derp_only"])
        self.assertEqual(data["regions"][0], {"region_id": 7, "probe_ms": 19.0})
        self.assertNotIn("192.0.2", r.stdout)

    def test_stopped_has_unknown_paths(self):
        with tempfile.TemporaryDirectory() as td:
            capture = Path(td) / "capture.json"
            capture.write_text(json.dumps({"BackendState": "Stopped", "Peer": {"a": {"Active": True, "CurAddr": "fake"}}}))
            r = cli("status", "--input", str(capture))
            self.assertEqual(json.loads(r.stdout)["peers"][0]["path"], "unknown")

    def test_fail_without_exposing_bad_contents(self):
        with tempfile.TemporaryDirectory() as td:
            capture = Path(td) / "capture.json"
            capture.write_text('{"BackendState": "secret-host", "Peer": []}')
            r = cli("status", "--input", str(capture))
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("secret-host", r.stderr)
