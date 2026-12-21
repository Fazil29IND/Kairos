"""WS8. Arithmetic is isolated from ratification. No silent missing-score policy."""
from collections import defaultdict
from fractions import Fraction as F
from math import isfinite
from statistics import median, correlation, mean, pstdev
import re
from .scorer import AREAS


class Hold(ValueError):
    """Manual review or input needed before the operation can finish."""


def require(ok, note):
    if not ok:
        raise Hold(note)


def number(x, lo, hi):
    return type(x) in (float, int) and isfinite(x) and lo <= x <= hi


def team_id(team):
    require(isinstance(team, str) and re.fullmatch(r"Team #[0-9]{3}",team), "Blind team ID required")


def judge_id(judge):
    require(isinstance(judge,str) and re.fullmatch(r"J[0-9]{3}",judge), "Blind judge ID required")


def weights_ok(weights):
    require(isinstance(weights,dict) and set(weights) == set(AREAS)
            and all(number(x,0,100) for x in weights.values())
            and sum(F(str(x)) for x in weights.values()) == 100, "Provide seven weights summing to 100")


def scored_row(row, judge=False):
    require(isinstance(row,dict) and set(row) == set(AREAS), "All seven modules required. No imputation")
    require(all(number(x,1,5) and (not judge or type(x) is int) for x in row.values()),
            "Invalid 1-5 score")


def rank(values):
    """Average one-based ranks for ties."""
    positions = defaultdict(list)
    for k, x in enumerate(sorted(values,key=values.get),1):
        positions[values[x]].append(k)
    return {key: F(sum(positions[x]),len(positions[x])) for key,x in values.items()}


def weighted(row, weights):
    return sum(F(str(weights[a]))*F(str(row[a])) for a in AREAS) / 100


def normalize(matrix, weights):
    weights_ok(weights)
    require(bool(matrix),"Empty cohort")
    for team,row in matrix.items():
        team_id(team)
        scored_row(row)
    cells = {t:{} for t in matrix}
    for area in AREAS:
        for t,r in rank({t:matrix[t][area] for t in matrix}).items():
            cells[t][area] = 100*(r-F(1,2))/len(matrix)
    return {team:{"percentiles":{a:float(x) for a,x in row.items()},
                  "total":float(weighted(row,weights))} for team,row in cells.items()}


def panel(rows, gold=False):
    require(isinstance(rows, dict) and bool(rows),"No judges")
    if gold:
        require(3 <= len(rows) <= 5,"T8.5 requires 3-5 distinct judges per project")
    for judge,row in rows.items():
        judge_id(judge)
        scored_row(row,judge=True)
    return {a:median(r[a] for r in rows.values()) for a in AREAS}


def check_reason(ai, human, gap_limit, reason):
    require(number(gap_limit,0,4), "Set the organizer's large-gap limit in rubric points")
    require(number(ai,1,5) and type(human) is int and 1<=human<=5,"Invalid rating")
    if abs(ai-human) > gap_limit:
        require(isinstance(reason,str) and reason.strip(), "Written judge reason required before saving")


def validate_live(record, ai_pitch, gap_limit):
    keys = {"team","judge","pitch","delivery","timestamp","justification","reason"}
    require(isinstance(record,dict) and set(record) == keys,"Unexpected live form fields")
    team_id(record["team"])
    judge_id(record["judge"])
    require(type(record["delivery"]) is int and 1<=record["delivery"]<=5,"Check delivery")
    require(isinstance(record["timestamp"],str) and re.fullmatch(r"[0-9]{2}:[0-5][0-9]",record["timestamp"]),
            "Use MM:SS for the live observation")
    require(isinstance(record["justification"],str) and record["justification"].strip()
            and isinstance(record["reason"],str), "Explain the observed evidence")
    check_reason(ai_pitch,record["pitch"],gap_limit,record["reason"])
    return dict(record)


def combine(ai, votes, reasons, *, weights, ai_percent, gap_limit):
    """votes[team][judge][area]. Reasons have the same layout and may be sparse."""
    require(number(ai_percent,0,100),"Explicit blend required")
    require(bool(ai) and ai.keys()==votes.keys(),"AI and judge rosters must match exactly")
    human = {}
    for t,by_judge in votes.items():
        scored_row(ai[t])
        human[t] = panel(by_judge)
        for j,row in by_judge.items():
            for a,v in row.items():
                check_reason(ai[t][a],v,gap_limit,reasons.get(t,{}).get(j,{}).get(a,""))
    left, right = normalize(ai,weights), normalize(human,weights)
    result = {}
    for t in ai:
        x,y = left[t]["total"],right[t]["total"]
        result[t] = dict(ai=x,judges=y,blended=(ai_percent*x+(100-ai_percent)*y)/100)
    return result


def spearman(x,y):
    require(x.keys()==y.keys() and len(x)>=2,"Unmatched pairs")
    xx,yy = rank(x),rank(y)
    if len(set(xx.values()))==1 or len(set(yy.values()))==1:
        return None
    return round(correlation([float(xx[k]) for k in x],[float(yy[k]) for k in x]),12)


def calibrate(ai, judges, weights):
    """T8.5 and Q2. Input is the aligned, pre-blend module matrix."""
    weights_ok(weights)
    require(len(ai)==10 and ai.keys()==judges.keys(),"Need 10 matched gold projects")
    require(3 <= len({j for row in judges.values() for j in row}) <= 5,
            "Use a gold panel of 3-5 judges")
    human = {}
    for t in ai:
        team_id(t)
        scored_row(ai[t])
        human[t] = panel(judges[t],gold=True)
    correlations, error = {}, {}
    for a in AREAS:
        correlations[a]=spearman({t:ai[t][a] for t in ai},{t:human[t][a] for t in ai})
        error[a]=mean(abs(ai[t][a]-human[t][a]) for t in ai)
    overall=spearman({t:weighted(r,weights) for t,r in ai.items()},
                     {t:weighted(r,weights) for t,r in human.items()})
    passed=(overall is not None and overall>=0.7 and
            all(v is not None and v>=0.5 for v in correlations.values()))
    return dict(overall=overall, criteria=correlations, mean_absolute_error=error,
                meets_q2=passed, review=[a for a,v in correlations.items() if v is None or v<0.5])


def repeatability(triples):
    """Q1. One row per project, model and criterion, with three repeat ratings."""
    require(bool(triples) and all(len(x)==3 and all(number(v,1,5) for v in x) for x in triples),
            "Three ratings per unit required")
    return [{"median":median(x),"sd":pstdev(x),"within_sd_target":pstdev(x)<=.5} for x in triples]


def paired_bias(kind, pairs):
    """Measure raw score changes on independently assessed pairs."""
    require(kind in {"identity","verbosity","fluency","stack","buzzword","injection"} and pairs,
            "Provide labeled pairs")
    require(all(number(a,1,5) and number(b,1,5) for a,b in pairs),"Invalid paired scores")
    shifts=[abs(a-b) for a,b in pairs]
    value=mean(shifts) if kind=="identity" else max(shifts)
    limit={"identity":.2,"injection":.5}.get(kind,.3)
    meets=all(b<=a for a,b in pairs) if kind=="buzzword" else value<=limit+1e-12
    return dict(n=len(pairs),mean_absolute=mean(shifts),maximum=max(shifts),meets_shift_rule=meets)


def detection(planted, flagged):
    require(bool(planted),"No labeled positive cases")
    return len(set(planted)&set(flagged))/len(set(planted))


def model_review(gaps, threshold):
    require(number(threshold,0,4) and len(gaps)==30 and all(number(v,0,4) for v in gaps.values()),
            "Q8 requires 30 measured gaps and an explicit threshold")
    queue=sorted(t for t,v in gaps.items() if v>threshold)
    return dict(queue=queue,rate=len(queue)/30)

