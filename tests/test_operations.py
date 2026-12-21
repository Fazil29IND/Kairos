"""Regression tests of operational WS7/8 paths. No event ballots or approvals."""
import unittest
import copy
import tempfile
from pathlib import Path
from engine.aggregation import Hold
from engine.content import item, digest, compare
from engine.evaluator import request
from engine.pilot import load, save
from ws78.grounded import passage_inputs, PREFIX
from ws78.handoff import coverage, validate_ballot, receive, review_queue, blend_with_live, diagnostic_report
from ws78.clearance import _verify_source_run
from ws78.trials import injection_cases, planted_claims
from ws78.benchmarks import run_q7
from test_event import payload
from test_panel import inputs
from test_clearance import _make_run


def card(pitch=1,reason=""):
    return dict(team="Team #000",judge="J000",pitch=pitch,delivery=3,
                timestamp="00:08",justification="Arithmetic test only",reason=reason)


class Operations(unittest.TestCase):
    def test_ai_totals_without_a_judge_panel(self):
        from ws78.handoff import ai_totals
        data=payload()
        data["policy"].pop("ai_percent")
        data["policy"].pop("gap_limit")
        for r in data["projects"]:
            r.pop("judges")
            for m in r["modules"].values():
                m["status"]="advisory"
        result=ai_totals(data)
        self.assertEqual(result["results"]["Team #000"]["total"],10)
        self.assertIsNone(result["event_ranking"])
        for change in (dict(eligible_score=None),dict(flags=["claim_review"]),dict(citations=[]),
                       dict(status="review"),dict(raw_score=4),dict(decision="override")):
            invalid=copy.deepcopy(data)
            invalid["projects"][0]["modules"]["idea"].update(change)
            with self.assertRaises(Hold):ai_totals(invalid)
    def test_paired_role_average_preserves_unmatched_passages(self):
        from ws78.paired import combine_readings
        before={"P":{"action":0.3,"problem":0.5},"X":{"problem":0.6}}
        after={"P":{"action":0.7,"problem":0.1}}
        self.assertEqual(combine_readings(before,after),
                         {"P":{"action":0.5,"problem":0.3},"X":{"problem":0.6}})
        with self.assertRaises(Hold):
            combine_readings(before,{"UNKNOWN":{}})

    def test_paired_reader_has_no_context_for_test_only_or_disputed_claims(self):
        ev={"S1":item("slide","deck:p1","Driver reserves."),
            "D1":item("demo","log:L1","Reservation observed."),
            "X1":item("test","out:L1","Test completed.")}
        for check in ({"X1":"supports"},{"D1":"inconclusive"},{"D1":"supports","X1":"contradicts"},{}):
            claims=[dict(source="S1",quote="Driver reserves.",checks=check)]
            req=request("idea",ev,compare(claims,ev))
            self.assertEqual(passage_inputs(req),({"S1":"Driver reserves."},{}))

    def test_manual_cards_hide_model_information(self):
        from ws78.cards import export_cards,safe
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            source,_=_make_run(p/"source")
            export_cards(source,p/"cards")
            packet=(p/"cards/blind-evidence.html").read_text(encoding="utf8")
            trace=(p/"cards/score-review.html").read_text(encoding="utf8")
            self.assertIn("Shelters lose track",packet)
            for field in ("Median","Model gap","Audit head"):
                self.assertNotIn(field,packet)
                self.assertIn(field,trace)
            self.assertNotIn("<script>",safe("<script>"))
            quarantined,_=_make_run(p/"quarantine",upstream=["suspected_injection"])
            with self.assertRaises(Hold):export_cards(quarantined,p/"blocked")

    def test_comparison_rejects_unchanged_candidate(self):
        from operations import calibration_pair
        matrix,forms=inputs()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"change.json"
            with self.assertRaises(Hold):
                calibration_pair(matrix,matrix,forms,p)
            self.assertFalse(p.exists())
            candidate=copy.deepcopy(matrix)
            candidate["projects"][0]["modules"]["idea"]["score"]=2
            calibration_pair(matrix,candidate,forms,p)
            self.assertIsNone(load(p)["sign_off"])

    def test_full_and_partial_evidence(self):
        ev={"S1":item("slide","deck:p1","Driver reserves. One billion users."),
            "D1":item("demo","log:L1","Reservation succeeded.")}
        checks=[dict(source="S1",quote="Driver reserves.",checks={"D1":"supports"})]
        inventory=coverage(ev,checks)
        self.assertEqual(inventory["unlinked_spans"][0]["quote"],"One billion users.")
        self.assertEqual(inventory["unlinked_spans"][0]["offset"],17)
        self.assertTrue(inventory["requires_review"])
        lines,refs=passage_inputs(request("idea",ev,compare(checks,ev)))
        self.assertFalse(refs)
        self.assertEqual(lines["S1"],ev["S1"]["text"])
        ev["S1"]["text"]="Driver reserves."
        checked=compare(checks,ev)
        self.assertFalse(coverage(ev,checks)["requires_review"])
        self.assertEqual(passage_inputs(request("idea",ev,checked)),
                         ({"S1":PREFIX+"Driver reserves."},{"S1":["D1"]}))
        self.assertEqual(passage_inputs(request("pitch",ev,checked))[1],{})
        ev["X1"]=item("test","test:L1","Rejected")
        checks[0]["checks"]["X1"]="contradicts"
        self.assertFalse(passage_inputs(request("idea",ev,compare(checks,ev)))[1])

    def test_queue_keeps_missing_policy_and_strict_boundary(self):
        decisions=[dict(area="idea",team="Team #001",model_gap=2,flags=[],score=3,status="advisory")]
        self.assertIsNone(review_queue(decisions,None)["above_threshold"])
        self.assertEqual(review_queue(decisions,2)["above_threshold"],0)
        self.assertEqual(review_queue(decisions,1)["above_threshold"],1)
        with self.assertRaises(Hold):
            review_queue(decisions*2,1)

    def test_live_import_rechecks_before_persisting(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            data=payload()
            data["policy"]["gap_limit"]=1
            save(p/"matrix.json",data)
            save(p/"ballot.json",card(3,"  "))
            with self.assertRaises(Hold):
                receive(p/"matrix.json",p/"ballot.json",p/"saved")
            self.assertFalse((p/"saved").exists())
            self.assertEqual(validate_ballot(data,card(2))["pitch"],2)
            save(p/"ballot.json",card(3,"Observed at 00:08"))
            loc=receive(p/"matrix.json",p/"ballot.json",p/"saved")
            self.assertTrue(loc.is_file())
            with self.assertRaises(FileExistsError):
                receive(p/"matrix.json",p/"ballot.json",p/"saved")

    def test_live_blend_rejects_missing_changed_and_duplicate_ballots(self):
        matrix=payload()
        records=[]
        for team in matrix["projects"]:
            for j,row in team["judges"].items():
                record=dict(card(row["pitch"]),team=team["team"],judge=j)
                records.append(dict(record=record,matrix_digest=digest(matrix),ballot_digest=digest(record)))
        self.assertEqual(len(blend_with_live(matrix,records)["result"]),10)
        for wrong in [records[:-1],records+records[:1]]:
            with self.assertRaises(Hold):
                blend_with_live(matrix,wrong)
        records[0]["record"]["delivery"]=5
        with self.assertRaises(Hold):
            blend_with_live(matrix,records)

    def test_calibration_rejects_override(self):
        matrix,forms=inputs()
        report=diagnostic_report(matrix,forms)
        self.assertEqual(len(report["by_absolute_error"]),70)
        matrix["projects"][0]["modules"]["idea"]["decision"]="override"
        with self.assertRaises(Hold):
            diagnostic_report(matrix,forms)

    def test_changed_score_with_unchanged_audit_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            run,scores=_make_run(Path(d)/"run")
            scores["idea"]["score"]=5
            save(run/"scores.json",scores)
            with self.assertRaises(Hold):
                _verify_source_run(run)

    def test_q7_denominator_checked(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            stats=planted_claims(root/"trial")
            self.assertEqual(stats["flagged_fake_count"],15)
            self.assertEqual(stats["false_positive_count"],0)
            spec=load(root/"trial/cases.json")
            spec["cases"][0]["planted_fake_indices"]=[4]
            with self.assertRaises(Hold):
                run_q7(spec,root/"invalid")

    def test_exact_text_required(self):
        ev={"R1":item("readme","README:L1","A future feature.")}
        with self.assertRaises(ValueError):
            coverage(ev,[dict(source="R1",quote="A real feature.",checks={})])
        self.assertTrue(coverage(ev,[])["requires_review"])

    def test_duplicate_checked_quotes(self):
        ev={"R1":item("readme","README:L1","A claim.")}
        with self.assertRaises(Hold):
            coverage(ev,[dict(source="R1",quote="A claim.",checks={})]*2)
