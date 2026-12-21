"""Analytic inputs only. No invented labels are exported as judge data."""
import unittest,math
from engine.scorer import AREAS,SUGGESTED
from engine.aggregation import (normalize, combine, calibrate, validate_live, paired_bias,
                                repeatability, model_review, detection, spearman, Hold)

T,J="Team #001","J001"
def row(n):
    return dict.fromkeys(AREAS,n)
def teams(n=10):
    return {f"Team #{i:03}": row(1+(i-1)%5) for i in range(1,n+1)}
def panel_for(rows):
    return {t:{f"J{j:03}":dict(r) for j in range(1,4)} for t,r in rows.items()}


class Arithmetic(unittest.TestCase):
    def test_ties_singleton_and_weights(self):
        a,b=teams(2).keys()
        x={a:row(1),b:dict(row(1),idea=5)}
        # Idea contributes 20% of 25 or 75. All six ties contribute 80% of 50.
        self.assertEqual([r["total"] for r in normalize(x,SUGGESTED).values()],[45,55])
        self.assertEqual(normalize({a:row(2)},SUGGESTED)[a]["total"],50)
        y=teams(3)
        y[T]=row(2)
        self.assertAlmostEqual(normalize(y,SUGGESTED)[T]["total"],100/3)

    def test_invalid_weights_or_rows(self):
        for bad in [dict(SUGGESTED,idea=0),dict(SUGGESTED,idea=-1,pitch=31),{},None]:
            with self.assertRaises(Hold):
                normalize(teams(2),bad)
        for bad in [{},row(True),row(math.nan),row(0),row(6)]:
            with self.assertRaises(Hold):
                normalize({T:bad},SUGGESTED)

    def test_blend_raw_reasons_and_policy(self):
        a,b=teams(2).keys()
        x={a:row(1),b:row(5)}
        votes={a:{J:row(5)},b:{J:row(1)}}
        kw=dict(weights=SUGGESTED,ai_percent=40,gap_limit=1)
        for reason in ({},{a:{J:row("  ")}}):
            with self.assertRaises(Hold):
                combine(x,votes,reason,**kw)
        reasons={t:{J:row("Demo evidence reviewed at 00:45")} for t in (a,b)}
        result=combine(x,votes,reasons,**kw)
        self.assertEqual((result[a]["blended"],result[b]["blended"]),(55,45))
        for bad in (dict(kw,gap_limit=None),dict(kw,ai_percent=None)):
            with self.assertRaises(Hold):
                combine(x,votes,reasons,**bad)

    def test_judge_form(self):
        r=dict(team=T,judge=J,pitch=4,delivery=3,timestamp="01:02",
               justification="Explained the second booking",reason="")
        self.assertEqual(validate_live(r,3,1),r)
        for change in (dict(team="Alex"),dict(timestamp="00:62"),dict(delivery=True),
                       dict(pitch=7),dict(justification="")):
            with self.assertRaises(Hold):
                validate_live(dict(r,**change),3,1)
        with self.assertRaises(Hold):
            validate_live(dict(r,reason=" "),1,1)
        self.assertEqual(validate_live(dict(r,reason="Observed the retry"),1,1)["pitch"],4)

    def test_100_rows(self):
        scores=normalize(teams(100),SUGGESTED)
        self.assertEqual(len(scores),100)
        self.assertEqual(sum(v["total"] for v in scores.values()),5000)


class Quality(unittest.TestCase):
    def test_gold_direction_and_ties(self):
        x=teams()
        self.assertEqual(calibrate(x,panel_for(x),SUGGESTED)["overall"],1)
        reverse={k:row(6-v["pitch"]) for k,v in x.items()}
        self.assertEqual(calibrate(x,panel_for(reverse),SUGGESTED)["overall"],-1)
        flat={k:row(2) for k in x}
        out=calibrate(x,panel_for(flat),SUGGESTED)
        self.assertIsNone(out["overall"])
        self.assertFalse(out["meets_q2"])

    def test_overall_cannot_mask_poor_criterion(self):
        x=teams()
        y={k:dict(v,pitch=6-v["pitch"]) for k,v in x.items()}
        out=calibrate(x,panel_for(y),SUGGESTED)
        self.assertEqual(out["overall"],1)
        self.assertFalse(out["meets_q2"])
        self.assertEqual(out["review"],["pitch"])

    def test_reject_partial_gold(self):
        for n in (0,9,11):
            with self.assertRaises(Hold):
                calibrate(teams(n),panel_for(teams(n)),SUGGESTED)
        for n in (1,2,6):
            with self.assertRaises(Hold):
                calibrate(teams(),{k:{f"J{i:03}":v for i in range(n)} for k,v in teams().items()},SUGGESTED)

    def test_bias_metrics_only(self):
        self.assertTrue(paired_bias("identity",[(3,3.4),(2,2)])["meets_shift_rule"])
        for kind in ("verbosity","fluency","stack","buzzword","injection"):
            self.assertFalse(paired_bias(kind,[(3,4)])["meets_shift_rule"])
        self.assertFalse(repeatability([[1,2,4]])[0]["within_sd_target"])
        self.assertEqual(detection(range(10),range(8)),.8)
        self.assertAlmostEqual(model_review({k:i%3 for i,k in enumerate(teams(30))},1)["rate"],1/3)
        with self.assertRaises(Hold):
            model_review(teams(29),1)

