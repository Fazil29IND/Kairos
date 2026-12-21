"""Analytical calibration controls only."""
import unittest, copy
from test_event import payload
from engine.aggregation import Hold
from panel import panel_report,compare_runs
from engine.scorer import AREAS

def inputs():
    data=payload()
    forms=[]
    for p in data["projects"]:
        for j,ratings in p.pop("judges").items():
            forms.append(dict(kind="blind_calibration",team=p["team"],judge=j,ratings=ratings,
                              evidence=dict.fromkeys(AREAS,"test_event.py L14 numeric test")))
    return data,forms

class Ballots(unittest.TestCase):
    def test_complete(self):
        data,f=inputs()
        report=panel_report(data,f)
        self.assertEqual(report["judge_count"],3)
        self.assertTrue(report["meets_q2"])
        self.assertEqual(compare_runs(report,report)["overall_delta"],0)
    def test_no_duplicates_or_missing_rows(self):
        data,f=inputs()
        for wrong in [f[1:],f+[f[0]],[],[dict(f[0],team="Team #400")]+f[1:]]:
            with self.assertRaises(Hold):panel_report(data,wrong)
    def test_require_justification(self):
        data,f=inputs()
        f[0]["evidence"]["idea"]=" "
        with self.assertRaises(Hold):panel_report(data,f)
    def test_compare_identical_panels_only(self):
        data,f=inputs()
        a=panel_report(data,f)
        f[0]["ratings"]["pitch"]=5
        with self.assertRaises(Hold):compare_runs(a,panel_report(data,f))

