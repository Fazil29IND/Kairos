"""Regression checks for operator inputs and live-reader selection."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

from engine.aggregation import Hold
from engine.pilot import load
from review_bundle import read_bundle
from run_cohort import read_projects
from ws78.handoff import preflight
from ws78.evidence_roles import EvidenceRoles
from ws78.benchmarks import run_injection_suite
import run_checks


class OperatorPaths(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.spec = self.base / "cohort.json"
        self.bundle = self.base / "project.json"
        self.project = load(Path(__file__).resolve().parents[1] / "templates/blind-bundle.json")

    def test_single_and_cohort_apply_identical_review_flags(self):
        self.bundle.write_text(json.dumps(self.project), encoding="utf-8-sig")
        one, _ = preflight(read_bundle(self.bundle))
        self.assertIn("unlinked_source_text", one["flags"])
        for entry in (self.bundle.name, self.project):
            self.spec.write_text(json.dumps({"projects": [entry]}), encoding="utf8")
            self.assertEqual(read_projects(self.spec)["projects"], [one])

    def test_external_duplicate_key_rejected_before_inference(self):
        self.spec.write_text(json.dumps({"projects": [self.bundle.name]}), encoding="utf8")
        self.bundle.write_text('{"team":"Team #101","team":"Team #102"}', encoding="utf8")
        with self.assertRaisesRegex(Hold, "Duplicate"):
            read_projects(self.spec)

    def test_invalid_flag_type_rejected(self):
        self.project["flags"] = "unchecked"
        self.spec.write_text(json.dumps({"projects": [self.project]}), encoding="utf8")
        with self.assertRaisesRegex(Hold, "flags"):
            read_projects(self.spec)

    def test_live_injection_uses_current_reader_and_closes_it(self):
        self.spec.write_text("{}", encoding="utf8")
        with (patch.dict(os.environ, {"WS_MODELS": "models"}),
              patch.object(sys, "argv", ["checks", "injection", str(self.spec), str(self.base), "--live"]),
              patch.object(run_checks, "provisioned", return_value={}),
              patch.object(run_checks, "EvidenceRoles", autospec=True) as constructor,
              patch.object(run_checks, "run_injection_suite", side_effect=RuntimeError("stop")) as suite):
            with self.assertRaisesRegex(RuntimeError, "stop"):
                run_checks.main()
            self.assertIs(suite.call_args.kwargs["backend"], constructor.return_value)
            constructor.return_value.close.assert_called_once()

    def test_live_injection_lock_names_reader(self):
        backend = MagicMock(spec=EvidenceRoles)
        backend.models = {"first": "a", "second": "b"}
        case = {"id": "one", "category": "direct", "evidence": self.project["evidence"]}
        out = self.base / "check"
        run_injection_suite({"cases": [case]}, out, backend)
        self.assertEqual(load(out / "injection.lock.json")["reader"]["name"], "evidence-roles-v3")


if __name__ == "__main__":
    unittest.main()
