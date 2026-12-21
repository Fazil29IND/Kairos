"""Case-level audit of disagreement. No score override, team-ID or passage-position rules."""
from copy import deepcopy
from pathlib import Path
from collections import defaultdict
from engine.pilot import load, save
from engine.content import digest
from engine.scorer import verify
from engine.evaluator import make_response
from engine.aggregation import require
from .cohort import check_cohort_outputs
from .evidence_roles import classify_sources, effective, VIEWS, CONTRAST


def verify_reading(req,usage,expected):
    """Reconstruct both the model input strings and the eligible vectors from a logged run."""
    auxiliary,context,linked=classify_sources(req)
    require(usage["excluded_from_core"]==auxiliary and usage["demo_context"]==context,
            "Role eligibility does not match source evidence")
    lines={key:[req["evidence"][key]["text"]] for key in req["primary"]}
    for key,ids in context.items():
        observed=" ".join(req["evidence"][k]["text"] for k in ids)
        lines[key].extend(t.format(quote=lines[key][0],observation=observed) for t in VIEWS)
    require(usage["temperature"]==0 and usage["passages_sha256"]==digest(lines)
            and usage["passages"]==sum(map(len,lines.values())),"Changed model input")
    require(set(usage["contextual"])==set(context) and
            all(len(v)==len(VIEWS) for v in usage["contextual"].values()),
            "Missing contextual reading")
    actual=effective(usage["verbatim"],usage["contrast"],usage["contextual"],auxiliary,context,linked)
    require(actual==expected,"Stored role vectors differ from recorded evidence")


def records(folder):
    """Bind the visible decisions to all six accepted responses and original prompts."""
    metrics=check_cohort_outputs(folder)
    rec=load(folder/"cohort.json")
    spec=load(folder/"cohort.lock.json")
    current=spec.get("reader",{}).get("name")=="evidence-roles-v3"
    if current:
        require(spec["reader"]["contrast"]==CONTRAST and spec["reader"]["contexts"]==list(VIEWS),
                "Different role examples or templates")
    log=verify(folder/"cohort.jsonl",rec["freeze"],rec["head"])
    indexed={}
    for r in log:
        if r["event"] not in ("prompt","accepted","decision"):
            continue
        key=(r["team"],r["area"])
        if r["event"]=="prompt":
            require(key not in indexed,"Duplicate prompt")
            indexed[key]=dict(request=r["request"],accepted={})
        elif r["event"]=="accepted":
            ex=indexed[key]
            slot=(r["model"],r["run"])
            require(slot not in ex["accepted"] and r["request_hash"]==digest(ex["request"]),
                    "Input or slot mismatch")
            require(r["version"]==spec["engines"][r["model"]],"Model version mismatch")
            if current:
                verify_reading(ex["request"],r["usage"],r["validated"]["readings"])
            ex["accepted"][slot]=r
        else:
            ex=indexed[key]
            require("decision" not in ex and len(ex["accepted"])==6,"Unexpected decision")
            for run in r["runs"]:
                saved=ex["accepted"][run["model"],run["run"]]
                require(run==dict(saved["validated"],model=run["model"],run=run["run"]),
                        "Run differs from its audited output")
                raw=make_response(ex["request"],run["readings"])
                require(all(raw[k]==run[k] for k in raw),"Decision does not follow rubric")
            ex["decision"]=r
    require(len(indexed)==metrics["scored"]==len(metrics["decisions"]),"Incomplete comparison")
    for row in metrics["decisions"]:
        decision=indexed[row["team"],row["area"]]["decision"]
        require(all(decision[k]==v for k,v in row.items()),"Metrics differ from score")
    return spec,indexed


def describe(ex):
    r=ex["decision"]
    results={}
    for name in sorted(r["centers"]):
        group=[ex["accepted"][name,i]["validated"] for i in (1,2,3)]
        first=group[0]
        require(all(x["basis"]==first["basis"] and x["score"]==first["score"] for x in group),
                "Unstable reading requires a run-by-run diagnosis")
        roles={}
        for k,values in first["readings"].items():
            ordered=sorted(values.items(),key=lambda x:-x[1])
            top=ordered[0][0] if ordered[0][1]>max(0,ordered[1][1]) else None
            roles[k]=dict(selected=top,similarities=values)
        results[name]=dict(scores=[g["score"] for g in group],basis=first["basis"],
                           roles=roles,justification=first["justification"],citations=first["citations"])
    return results


def ablations(ex):
    """Remove one passage's role signal, keeping the target text, checks and proof unchanged."""
    req=ex["request"]
    changes=[]
    for name in sorted(ex["decision"]["centers"]):
        raw=ex["accepted"][name,1]["validated"]
        for k,values in raw["readings"].items():
            altered=deepcopy(raw["readings"])
            altered[k]=dict.fromkeys(values,0.0)
            modified=make_response(req,altered)
            if modified.get("score")!=raw["score"] or modified.get("basis")!=raw["basis"]:
                changes.append(dict(model=name,neutralized=k,previous=raw["score"],
                                    recalculated=modified.get("score"),basis=modified.get("basis")))
    return changes


def contribution(ex):
    """Replay each old and revised role vector separately through the unchanged rubric."""
    req=ex["request"]
    result=[]
    for name in sorted(ex["decision"]["centers"]):
        entry=ex["accepted"][name,1]
        usage=entry["usage"]
        if "contrast" not in usage:
            continue
        core,context,linked=classify_sources(req)
        raw=usage["verbatim"]
        for label,aux,demos,examples in (("verbatim",{}, {},raw),
                                        ("context only",{},context,raw),
                                        ("context and examples",{},context,usage["contrast"]),
                                        ("all changes",core,context,usage["contrast"])):
            adjusted=effective(raw,examples,usage["contextual"],aux,demos,linked)
            simulated=make_response(req,adjusted)
            result.append(dict(model=name,condition=label,score=simulated.get("score"),
                               basis=simulated.get("basis")))
    return result


def comparison(before,after,out):
    prior,old=records(before)
    current,new=records(after)
    for field in ("bundles_sha256","bias_pairs_sha256","engines","settings","rubric","source","tools","schema"):
        require(prior[field]==current[field],f"Non-comparable runs: {field}")
    require(old.keys()==new.keys(),"Roster changed")
    cases=[]
    for key in sorted(old):
        a,b=old[key],new[key]
        require(a["request"]==b["request"],"Source evidence or rubric changed")
        first,last=a["decision"],b["decision"]
        cases.append(dict(team=key[0],area=key[1],original=first["centers"],current=last["centers"],
                          before_gap=first["model_gap"],after_gap=last["model_gap"],
                          original_flags=first["flags"],current_flags=last["flags"],
                          eligible_score=last.get("eligible_score"),
                          original_basis=[r["basis"] for r in first["runs"][::3]],
                          current_basis=[r["basis"] for r in last["runs"][::3]]))
    detailed=[]
    for row in cases:
        if not (row["before_gap"] or row["after_gap"] or row["original"]!=row["current"] or
                "review_missing_role_against_verified_finding" in row["original_flags"]):
            continue
        key=row["team"],row["area"]
        detailed.append(dict(**row,evidence=new[key]["request"]["evidence"],
                   verified=new[key]["request"]["verified"],claims=new[key]["request"]["claims"],
                   before=describe(old[key]),after=describe(new[key]),
                   role_replays=contribution(new[key]),
                   before_ablation=ablations(old[key]),after_ablation=ablations(new[key])))
    stats=dict(comparisons=len(cases),different_before=sum(r["before_gap"]>0 for r in cases),
               different_after=sum(r["after_gap"]>0 for r in cases),
               new_disagreements=sum(not r["before_gap"] and r["after_gap"]>0 for r in cases),
               resolved=sum(r["before_gap"]>0 and not r["after_gap"] for r in cases),
               changed_agreements=sum(not r["before_gap"] and r["original"]!=r["current"] for r in cases),
               eligible=sum(r["eligible_score"] is not None for r in cases),
               requests_identical=True,model_files_identical=True)
    save(out/"all-comparisons.json",cases)
    save(out/"case-evidence.json",detailed)
    save(out/"comparison-summary.json",stats)
    return stats
