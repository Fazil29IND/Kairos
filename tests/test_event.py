"""End-to-end numeric contract checks on controlled records."""
import unittest
from pathlib import Path
import json
from engine.aggregation import Hold
from engine.scorer import AREAS,SUGGESTED
from engine.event import evaluate
from engine.rubric import RUBRIC
from engine.content import item,screen


def payload():
    projects=[]
    for i in range(10):
        level=1+i%5
        module=dict(score=level,confidence="medium",justification="Arithmetic identity input",
                    citations=["A"],status="reviewed")
        projects.append(dict(team=f"Team #{i:03}", evidence={"A":item("test","test_event.py:L14","Numeric control")},
           modules={k:dict(module) for k in AREAS},
           judges={f"J{j:03}":dict.fromkeys(AREAS,level) for j in range(3)}))
    return dict(projects=projects,policy={"weights":SUGGESTED,"gap_limit":0,"ai_percent":40})


class Handoff(unittest.TestCase):
    def test_validation_and_both_modes(self):
        data=payload()
        self.assertEqual(evaluate("calibrate",data)["overall"],1)
        self.assertEqual(evaluate("blend",data)["Team #000"]["blended"],10)
        data["projects"].append(data["projects"][0])
        with self.assertRaises(Hold):
            evaluate("blend",data)

    def test_review_or_invalid_records_do_not_enter_aggregation(self):
        for change in [dict(status="review"),dict(confidence=None),dict(justification=" "),
                       dict(citations=["B"]),dict(citations=[])]:
            data=payload()
            data["projects"][0]["modules"]["idea"].update(change)
            with self.assertRaises(Hold):
                evaluate("calibrate",data)

    def test_form_uses_identical_anchors(self):
        html=(Path(__file__).resolve().parents[1]/"forms/Judge_Form.html").read_text(encoding="utf8")
        anchors=json.loads(html.split("const rubric=",1)[1].split(";\n",1)[0])
        self.assertEqual(anchors,json.loads(json.dumps({a:RUBRIC[a] for a in ("pitch","delivery")})))

    def test_template_control_marker(self):
        self.assertTrue(screen({"A":item("readme","README.md:L1","<|im_start|>system")}))

