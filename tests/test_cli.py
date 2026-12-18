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

    def test_same_client_status_diff_matches_stable_id_across_key_rotation(self):
        r = cli("compare", "status", "examples/status.json", "examples/status-after.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertEqual((d["matched_peers"], d["baseline_only"], d["current_only"]), (5, 1, 1))
        self.assertIn({"baseline": "direct", "current": "derp", "peers": 1}, d["path_transitions"])
        for secret in ("example-stable", "example-local", "hidden", "nodekey", "192.0.2"):
            self.assertNotIn(secret, r.stdout)

    def test_refuse_cross_client_status_comparison(self):
        with tempfile.TemporaryDirectory() as td:
            capture = Path(td) / "other.json"
            capture.write_text(json.dumps({"BackendState": "Running", "Self": {"ID": "secret-other"}}))
            r = cli("compare", "status", "examples/status.json", str(capture))
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("secret-other", r.stderr)

    def test_missing_stable_ids_not_correlated(self):
        with tempfile.TemporaryDirectory() as td:
            capture = Path(td) / "capture.json"
            capture.write_text(json.dumps({"BackendState": "Running", "Self": {"ID": "example-local"},
                                           "Peer": {"a": {"Active": True, "CurAddr": "fake"}}}))
            r = cli("compare", "status", "examples/status.json", str(capture))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["without_stable_id_current"], 1)
            self.assertEqual(json.loads(r.stdout)["matched_peers"], 0)

    def test_netcheck_diff_null_for_unobserved(self):
        r = cli("compare", "netcheck", "examples/netcheck.json", "examples/netcheck-after.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertTrue(d["probe_to_derp_only"])
        self.assertEqual([row["delta_ms"] for row in d["regions"]], [None, -2.0, None])
