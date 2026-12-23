"""Unit tests for Phase C calibration, leakage guard, sentinel, stress & backend compare."""
from __future__ import annotations

import unittest

from evaluation.calibration import build_blind_packets, evaluate_calibration, krippendorff_alpha_interval
from evaluation.check_split import check_holdout_split
from evaluation.compare_backends import compare_backends
from evaluation.sentinel import check_unanimous_anomaly
from evaluation.stress_ingest import run_stress_cases


class EvaluationKitTests(unittest.TestCase):
    def test_leakage_guard_catches_overlap(self):
        res = check_holdout_split({"T1": "Extra   meals unclaimed"}, {"H1": "extra meals unclaimed", "H2": "Different text"})
        self.assertFalse(res["clean"])
        self.assertEqual(len(res["overlaps"]), 1)
        clean = check_holdout_split({"T1": "Alpha project"}, {"H1": "Beta project"})
        self.assertTrue(clean["clean"])

    def test_blind_packets_deterministic(self):
        a = build_blind_packets(["TeamA", "TeamB", "TeamC"], seed=7)
        b = build_blind_packets(["TeamC", "TeamA", "TeamB"], seed=7)
        self.assertEqual(a, b)
        self.assertEqual([x["blind_id"] for x in a], ["Team #001", "Team #002", "Team #003"])

    def test_calibration_passes_and_computes_alpha(self):
        ai = {f"Team #{i:03d}": {"idea": (i % 5) + 1, "pitch": (i % 5) + 1} for i in range(1, 11)}
        judges = {
            t: {f"J{j:03d}": {"idea": int(ai[t]["idea"]), "pitch": int(ai[t]["pitch"])} for j in range(1, 4)}
            for t in ai
        }
        rep = evaluate_calibration(ai, judges)
        self.assertTrue(rep["meets_q2"], rep)
        self.assertEqual(rep["event_status"], "HOLD")
        self.assertEqual(krippendorff_alpha_interval({t: [3.0, 3.0, 3.0] for t in ("a", "b")}), None)
        self.assertEqual(krippendorff_alpha_interval({"a": [1.0, 1.0], "b": [5.0, 5.0]}), 1.0)

    def test_sentinel_and_stress_and_backend_compare(self):
        self.assertIn(
            "review_unanimous_low_with_supported_claims",
            check_unanimous_anomaly({"qwen3": 2, "smollm2": 2}, [{"status": "supported"}]),
        )
        stress = run_stress_cases()
        self.assertEqual(stress["passed"], stress["total"])
        cmp = compare_backends({"l1": {"a": 1, "b": 3, "c": 5}, "api": {"a": 1, "b": 4, "c": 5}}, {"l1": [120.0], "api": [450.0]})
        self.assertEqual(cmp["pairs"]["api_vs_l1"]["common_items"], 3)


if __name__ == "__main__":
    unittest.main()
