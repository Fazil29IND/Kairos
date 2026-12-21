"""Counterexamples and invariants for the WS7 role change. No expected team grades."""
from copy import deepcopy
from pathlib import Path
import unittest

from engine.aggregation import Hold
from engine.content import item,compare,digest
from engine.evaluator import request,make_response
from engine.reader import ROLES
from engine.scorer import summarize
from ws78.evidence_roles import classify_sources,effective,winner,mean_roles,CONTRAST
from ws78.diagnostics import records,verify_reading,ablations


def vote(role):
    return {r:0.7 if r==role else -0.2 for r in ROLES}


def fixture(area="pitch"):
    ev={
        "N":item("slide","slide:1","Caregivers miss appointment changes."),
        "A":item("slide","slide:2","A scheduler updates the appointment."),
        "L":item("slide","slide:3","The trial covered one facility."),
        "F":item("slide","slide:4","A blank slot results in an error."),
        "B":item("slide","slide:5","Compared with calls, missed changes fell from four to two."),
        "D":item("demo","demo:1","The new appointment time was displayed."),
        "E":item("demo","demo:2","A blank slot was rejected."),
        "T":item("test","test:1","Missed changes 4 to 2."),
        "X":item("demo","demo:3","The comparison view shows both counts.")}
    claims=[dict(source=k,quote=ev[k]["text"],checks=dict.fromkeys(v,"supports"))
            for k,v in (("A",["D"]),("F",["E"]),("B",["T","X"]))]
    verified={"limit":"L","exception":"E","baseline":"T"}
    return request(area,ev,compare(claims,ev),verified)


def project(req,raw,contrast,views):
    aux,context,linked=classify_sources(req)
    scores=effective(raw,contrast,views,aux,context,linked)
    return make_response(req,scores)


class EvidenceRoleTests(unittest.TestCase):
    def test_auxiliary_sources_are_distinct_from_core_roles(self):
        for area in ("idea","pitch"):
            req=fixture(area)
            aux,context,linked=classify_sources(req)
            self.assertEqual(set(aux),{"L","F","B"})
            self.assertEqual(context,{"A":["D"]})
            self.assertEqual(linked,{"A","F","B"})
            raw={k:vote("problem") for k in req["primary"]}
            raw["A"]=vote("action")
            raw["N"]=vote("slogan")
            self.assertNotIn("problem",project(req,raw,raw,{"A":[vote("action")]*2})["basis"])

    def test_ancillary_evidence_retained_for_eligible_levels(self):
        req=fixture()
        raw={k:vote("action") for k in req["primary"]}
        raw["N"]=vote("problem")
        value=project(req,raw,raw,{"A":[vote("action")]*2})
        self.assertEqual(value["basis"]["problem"],"N")
        self.assertEqual(value["basis"]["action"],"A")
        self.assertEqual(value["basis"]["limit"],"L")
        self.assertEqual(value["basis"]["exception"],"E")
        self.assertTrue({"D","E","X"}.issubset(value["citations"]))

    def test_action_still_requires_model_support(self):
        req=fixture()
        raw={k:vote("problem") for k in req["primary"]}
        value=project(req,raw,raw,{"A":[vote("problem")]*2})
        self.assertNotIn("action",value["basis"])
        self.assertLess(value["score"],3)

    def test_missing_need_cannot_be_replaced_by_a_benchmark(self):
        req=fixture("idea")
        raw={k:vote("slogan") for k in req["primary"]}
        raw.update(B=vote("problem"),A=vote("action"))
        self.assertEqual(project(req,raw,raw,{"A":[vote("action")]*2})["score"],2)

    def test_partial_unsupported_mixed_and_conflicting_quotes(self):
        for change in ["partial","absent","mixed","conflict"]:
            req=fixture()
            c=req["claims"][0]
            claims=[{k:c[k] for k in ("source","quote","checks")}]
            if change=="partial":claims[0]["quote"]="A scheduler"
            if change=="mixed":claims.append(dict(source="A",quote="appointment",checks={}))
            if change=="absent":claims[0]["checks"]={}
            if change=="conflict":claims[0]["checks"]["T"]="contradicts"
            verified=request("pitch",req["evidence"],compare(claims,req["evidence"]))
            self.assertNotIn("A",classify_sources(verified)[1])

    def test_sentence_position_and_team_are_irrelevant(self):
        req=fixture("idea")
        base=classify_sources(req)
        req["primary"].reverse()
        req["claims"].reverse()
        req["team"]="Team #999"
        self.assertEqual(classify_sources(req),base)

    def test_near_ties_are_not_coerced(self):
        v=mean_roles([vote("action"),vote("problem")])
        self.assertIsNone(winner(v))
        self.assertIsNone(winner(dict.fromkeys(ROLES,0.0)))
        self.assertEqual(winner(vote("problem")),"problem")

    def test_disagreement_policy_remains_active(self):
        models={"a":"v1","b":"v2"}
        rows=[dict(model=m,score=n,run=i,confidence="medium") for m,n in (("a",1),("b",5))
              for i in (1,2,3)]
        res=summarize(rows,models,1)
        self.assertEqual(res["model_gap"],4)
        self.assertEqual(res["centers"],{"a":1,"b":5})
        self.assertIn("model_disagreement",res["flags"])

    def test_examples_do_not_include_identifiers_or_fixture_sentences(self):
        from engine.controls import CASES
        originals={s.lower() for row in CASES for s in row}
        for samples in CONTRAST.values():
            for line in samples:
                self.assertNotIn(line.lower(),originals)
                self.assertNotIn("team #",line.lower())

    def test_tampered_role_reconstruction_is_rejected(self):
        req=fixture()
        raw={k:vote("action") for k in req["primary"]}
        aux,ctx,linked=classify_sources(req)
        views={"A":[vote("action")]*2}
        expected=effective(raw,raw,views,aux,ctx,linked)
        from ws78.evidence_roles import VIEWS
        lines={k:[req["evidence"][k]["text"]] for k in req["primary"]}
        lines["A"].extend(v.format(quote=lines["A"][0],observation=req["evidence"]["D"]["text"])
                          for v in VIEWS)
        usage=dict(temperature=0,verbatim=raw,contrast=raw,contextual=views,
                   demo_context=ctx,excluded_from_core=aux,passages_sha256=digest(lines),
                   passages=sum(map(len,lines.values())))
        verify_reading(req,usage,expected)
        changed=deepcopy(expected)
        changed["F"]=vote("problem")
        with self.assertRaises(Hold):verify_reading(req,usage,changed)
        with self.assertRaises(Hold):verify_reading(req,{**usage,"passages_sha256":"changed"},expected)
