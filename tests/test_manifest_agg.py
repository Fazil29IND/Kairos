"""Unit tests for ws78.manifest_agg T8.4 cross-workstream manifest aggregator."""
from pathlib import Path
import tempfile
import unittest

from engine.aggregation import Hold
from engine.scorer import AREAS
from ws78.manifest_agg import aggregate_manifests

ROOT = Path(__file__).resolve().parents[1]


class ManifestAggTests(unittest.TestCase):
    def test_incomplete_when_peer_modules_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = {
                "event_id": "test-event",
                "external_storage_verified": False,
                "independent_head_copy": False,
                "organizer_freeze_approved": False,
                "modules": {a: None for a in AREAS},
            }
            spec["modules"]["idea"] = {"status": "frozen", "local_run_dir": str(ROOT / "archive/reports")}
            spec["modules"]["pitch"] = {"status": "frozen", "local_run_dir": str(ROOT / "archive/reports")}
            out = aggregate_manifests(spec, Path(tmp) / "release.json")
            self.assertEqual(out["frozen_areas"], ["idea", "pitch"])
            self.assertEqual(len(out["pending_areas"]), 5)
            self.assertFalse(out["event_freeze_ready"])
            self.assertTrue(out["modules"]["idea"]["chain_verified"])

    def test_ready_only_when_all_seven_and_protections_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = {
                "event_id": "test-event",
                "external_storage_verified": True,
                "independent_head_copy": True,
                "organizer_freeze_approved": True,
                "modules": {
                    a: {
                        "status": "frozen",
                        "tool_versions": {"tool": "1.0"},
                        "config_sha256": "a" * 64,
                        "audit_head": "b" * 64,
                        "artifact_uri": f"immutable://{a}",
                    }
                    for a in AREAS
                },
            }
            out = aggregate_manifests(spec, Path(tmp) / "ready.json")
            self.assertTrue(out["event_freeze_ready"])
            self.assertEqual(out["pending_areas"], [])

    def test_rejects_missing_area_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(Hold):
                aggregate_manifests({"event_id": "x", "modules": {"idea": None}}, Path(tmp) / "bad.json")


if __name__ == "__main__":
    unittest.main()
