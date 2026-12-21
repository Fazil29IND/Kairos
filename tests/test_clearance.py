"""Unit tests for ws78.clearance human-review clearance workflow."""
from pathlib import Path
import json
import tempfile
import unittest

from engine.aggregation import Hold
from engine.content import canonical, digest, file_hash, item
from engine.evaluator import make_response, request
from engine.pilot import load
from engine.reader import ROLES
from engine.scorer import Audit, freeze, score, verify
from ws78.clearance import clear_run

ROOT = Path(__file__).resolve().parents[1]


class StubBackend:
    models = {"m1": "v1", "m2": "v2"}

    def __init__(self, role_map=None):
        self.role_map = role_map or {}

    def __call__(self, model, run, req):
        readings = {
            k: {r: (0.7 if r == self.role_map.get(k, "slogan") else -0.1) for r in ROLES}
            for k in req["primary"]
        }
        return canonical(make_response(req, readings)), {"prompt_tokens": 10, "passages": len(readings)}


def _make_run(folder, *, upstream=()):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    ev = {
        "S1": item("slide", "deck.pdf:p1:L1", "Shelters lose track of spare meals."),
        "S2": item("slide", "deck.pdf:p1:L2", "Drivers reserve available pickups."),
        "D1": item("demo", "demo.log:L1", "Driver 1 reserved; driver 2 rejected."),
    }
    claims = [{
        "source": "S2",
        "quote": "Drivers reserve available pickups.",
        "checks": {"D1": "supports"},
        "status": "supported",
        "demo_support": True,
        "review": False,
        "locators": {"S2": "deck.pdf:p1:L2", "D1": "demo.log:L1"},
    }]
    spec = {"models": StubBackend.models, "mode": "unit-test"}
    mark = freeze(folder / "review.lock.json", spec)
    audit = Audit(folder / "audit.jsonl", mark)
    backend = StubBackend({"S1": "problem", "S2": "action"})
    scores = {
        area: score("Team #001", area, ev, claims, backend, audit, disagreement=1, upstream=upstream)
        for area in ("idea", "pitch")
    }
    verify(folder / "audit.jsonl", mark, audit.head)
    (folder / "scores.json").write_text(json.dumps(scores, indent=2), encoding="utf-8")
    (folder / "summary.json").write_text(
        json.dumps({"freeze": mark, "head": audit.head, "event_ranking": None}, indent=2),
        encoding="utf-8",
    )
    return folder, scores


class ClearanceTests(unittest.TestCase):
    def test_approve_and_hold_preserve_raw_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir, _ = _make_run(Path(tmp) / "run")
            before_scores = file_hash(run_dir / "scores.json")
            before_audit = file_hash(run_dir / "audit.jsonl")
            spec = {
                "reviewer": "J001",
                "authority_ref": "TEST-D18-001",
                "decisions": {
                    "idea": {
                        "decision": "approve",
                        "score": 3,
                        "justification": "Verified problem, action, and sequential booking demo.",
                        "citations": ["S1", "S2", "D1"],
                        "confidence": "medium",
                    },
                    "pitch": {
                        "decision": "hold",
                        "score": None,
                        "justification": "Awaiting audio timestamp verification.",
                        "citations": ["S1"],
                        "confidence": None,
                    },
                },
            }
            summary, modules = clear_run(run_dir, spec, Path(tmp) / "cleared")
            self.assertEqual(summary["cleared_areas"], ["idea"])
            self.assertEqual(summary["held_areas"], ["pitch"])
            self.assertFalse(summary["ready_for_event_blend"])
            self.assertEqual(modules["idea"]["status"], "reviewed")
            self.assertEqual(modules["idea"]["score"], 3)
            self.assertEqual(modules["pitch"]["status"], "review")
            self.assertEqual(file_hash(run_dir / "scores.json"), before_scores)
            self.assertEqual(file_hash(run_dir / "audit.jsonl"), before_audit)

    def test_override_requires_score_and_rejects_approve_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir, _ = _make_run(Path(tmp) / "run")
            bad_approve = {
                "reviewer": "R002",
                "authority_ref": "TEST-D18-002",
                "decisions": {
                    "idea": {
                        "decision": "approve",
                        "score": 4,
                        "justification": "Mismatch should fail.",
                        "citations": ["S1", "D1"],
                        "confidence": "medium",
                    },
                    "pitch": {
                        "decision": "hold",
                        "score": None,
                        "justification": "Hold.",
                        "citations": [],
                        "confidence": None,
                    },
                },
            }
            with self.assertRaises(Hold):
                clear_run(run_dir, bad_approve, Path(tmp) / "out1")

            good_override = {
                "reviewer": "R002",
                "authority_ref": "TEST-D18-002",
                "decisions": {
                    "idea": {
                        "decision": "override",
                        "score": 2,
                        "justification": "Human review found workflow incomplete.",
                        "citations": ["S1", "D1"],
                        "confidence": "low",
                    },
                    "pitch": {
                        "decision": "override",
                        "score": 2,
                        "justification": "Human review lowered pitch clarity.",
                        "citations": ["S2", "D1"],
                        "confidence": "low",
                    },
                },
            }
            summary, modules = clear_run(run_dir, good_override, Path(tmp) / "out2")
            self.assertTrue(summary["ready_for_event_blend"])
            self.assertEqual(modules["idea"]["raw_score"], 3)
            self.assertEqual(modules["idea"]["score"], 2)

    def test_injection_hold_requires_ws5_clearance(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir, _ = _make_run(Path(tmp) / "run", upstream=["suspected_injection"])
            spec = {
                "reviewer": "J001",
                "authority_ref": "TEST-D18-003",
                "decisions": {
                    "idea": {
                        "decision": "override",
                        "score": 3,
                        "justification": "Attempt without WS5 clearance.",
                        "citations": ["S1", "D1"],
                        "confidence": "low",
                    },
                    "pitch": {
                        "decision": "hold",
                        "score": None,
                        "justification": "Hold pending WS5.",
                        "citations": [],
                        "confidence": None,
                    },
                },
            }
            with self.assertRaises(Hold):
                clear_run(run_dir, spec, Path(tmp) / "blocked")

    def test_tampered_source_audit_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir, _ = _make_run(Path(tmp) / "run")
            audit_file = run_dir / "audit.jsonl"
            audit_file.write_text(audit_file.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            # Tamper a field inside the recorded audit log.
            lines = audit_file.read_text(encoding="utf-8").splitlines()
            first = json.loads(lines[0])
            first["team"] = "Team #999"
            lines[0] = json.dumps(first)
            audit_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
            spec = load(ROOT / "templates/clearance-input.json")
            spec["reviewer"] = "J001"
            spec["authority_ref"] = "TEST"
            with self.assertRaises(ValueError):
                clear_run(run_dir, spec, Path(tmp) / "out")

    def test_archived_pilot_clear_hold_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = load(ROOT / "templates/clearance-input.json")
            spec["reviewer"] = "J001"
            spec["authority_ref"] = "SYNTHETIC-HOLD-CHECK"
            spec["decisions"]["idea"]["justification"] = "Holding pilot record."
            spec["decisions"]["pitch"]["justification"] = "Holding pilot record."
            summary, _ = clear_run(ROOT / "archive/reports", spec, Path(tmp) / "pilot-hold")
            self.assertEqual(summary["held_areas"], ["idea", "pitch"])
            self.assertFalse(summary["ready_for_event_blend"])


if __name__ == "__main__":
    unittest.main()
