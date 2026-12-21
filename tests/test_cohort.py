"""Unit tests for ws78.cohort generalized Q1 / Q3-Q6 / Q8 runner."""
from pathlib import Path
import tempfile
import unittest

from engine.aggregation import Hold
from engine.content import canonical, item
from engine.evaluator import make_response
from engine.reader import ROLES
from ws78.cohort import run_cohort


class StubBackend:
    models = {"m1": "v1", "m2": "v2"}

    def __init__(self, split_team=None):
        self.split_team = split_team

    def __call__(self, model, run, req):
        def role_for(k, txt):
            if "need" in txt.casefold():
                return "problem"
            if "reserve" in txt.casefold():
                if self.split_team and model == "m2" and "SPLIT" in txt:
                    return "slogan"
                return "action"
            return "slogan"

        readings = {
            k: {r: (0.7 if r == role_for(k, req["evidence"][k]["text"]) else -0.1) for r in ROLES}
            for k in req["primary"]
        }
        return canonical(make_response(req, readings)), {"prompt_tokens": 5, "passages": len(readings)}


def _bundle(team, extra=""):
    text = f"Drivers reserve available pickups.{extra}"
    return {
        "team": team,
        "flags": [],
        "evidence": {
            "S1": item("slide", "deck.pdf:p1:L1", "Shelters need timely meal tracking."),
            "S2": item("slide", "deck.pdf:p1:L2", text),
            "D1": item("demo", "demo.log:L1", "Job 7 accepted then rejected."),
        },
        "claims": [{"source": "S2", "quote": text, "checks": {"D1": "supports"}}],
        "verified": {},
    }


class CohortTests(unittest.TestCase):
    def test_bias_pair_and_pending_q8(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = {
                "source": "unit_test_synthetic",
                "areas": ["idea", "pitch"],
                "disagreement_limit": None,
                "projects": [_bundle("Team #001"), _bundle("Team #002", " Using AI blockchain buzzwords.")],
                "bias_pairs": [{"kind": "buzzword", "baseline_team": "Team #001", "variant_team": "Team #002"}],
            }
            metrics = run_cohort(spec, StubBackend(), Path(tmp) / "cohort")
            self.assertEqual(metrics["projects"], 2)
            self.assertEqual(metrics["scored"], 4)
            self.assertEqual(metrics["q8_status"], "pending_policy_or_requires_30_projects")
            self.assertEqual(len(metrics["bias"]), 2)
            self.assertTrue(all(b["result"]["meets_shift_rule"] for b in metrics["bias"]))

    def test_q8_runs_with_30_projects_and_explicit_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            projects = [_bundle(f"Team #{i:03}", " SPLIT" if i == 5 else "") for i in range(1, 31)]
            spec = {
                "source": "unit_test_30",
                "areas": ["idea"],
                "disagreement_limit": 0,
                "projects": projects,
                "bias_pairs": [],
            }
            metrics = run_cohort(spec, StubBackend(split_team=True), Path(tmp) / "cohort30")
            self.assertEqual(metrics["q8_status"], "evaluated")
            self.assertEqual(metrics["q8"]["idea"]["queue"], ["Team #005"])
            self.assertEqual(metrics["different_module_medians"], 1)

    def test_rejects_duplicate_team_and_bad_bias_ref(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = {
                "source": "unit_test",
                "areas": ["idea"],
                "disagreement_limit": None,
                "projects": [_bundle("Team #001"), _bundle("Team #001")],
                "bias_pairs": [],
            }
            with self.assertRaises(Hold):
                run_cohort(spec, StubBackend(), Path(tmp) / "dup")


if __name__ == "__main__":
    unittest.main()
