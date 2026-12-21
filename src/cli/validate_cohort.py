"""Q1 and Q3-Q8 pilot on synthetic evidence. No judge ratings or official thresholds."""
from pathlib import Path
from collections import Counter
from time import perf_counter
import json, os, sys
from engine.aggregation import paired_bias
from engine.content import compare, digest, file_hash
from engine.controls import casebook, bias_pairs
from engine.scorer import score, Audit, verify, manifest, freeze, Local
from engine.pilot import load, save, provisioned, MODEL_SHA


def compact(r):
    keys=("team","area","score","centers","model_gap","sd","status","flags","eligible_score")
    return {k:r.get(k) for k in keys}


def check_outputs(folder):
    spec=load(folder/"quality.lock.json")
    report=load(folder/"quality.json")
    if digest(spec)!=report["freeze"]:
        raise ValueError("Quality freeze mismatch")
    records=verify(folder/"quality.jsonl",report["freeze"],report["head"])
    if records[-1]["event"]!="metrics" or digest(report["metrics"])!=records[-1]["metrics"]:
        raise ValueError("Changed quality results")
    return report["metrics"]


def execute(folder,models):
    start=perf_counter()
    cases=list(casebook())
    pairs=list(bias_pairs())
    folder.mkdir(exist_ok=False,parents=True)
    spec=manifest(MODEL_SHA,dict(use="synthetic_workstream_tests",disagreement_limit=None))
    spec["cases"]=digest(cases)
    spec["variations"]=digest(pairs)
    spec["runner"]=file_hash(Path(__file__))
    mark=freeze(folder/"quality.lock.json",spec)
    log=Audit(folder/"quality.jsonl",mark)
    local=Local(provisioned(models))
    decisions=[]
    bias=[]
    try:
        for area in ("idea","pitch"):
            def assess(b):
                rows=b["evidence"]
                return score(b["team"],area,rows,compare(b["claims"],rows),local,log,
                             disagreement=None,verified=b.get("verified"),upstream=b["flags"])
            group=[]
            for i,c in enumerate(cases):
                r=assess(c)
                group.append(compact(r))
                print(area,c["team"],r.get("centers"),"gap",r.get("model_gap"),round(perf_counter()-start,1),flush=True)
            decisions.extend(group)
            for label,base,variant in pairs:
                before=group[12]
                after=compact(assess(variant))
                measured=before["score"] is not None and after["score"] is not None
                paired=paired_bias(label,[(before["score"],after["score"])]) if measured else None
                bias.append(dict(kind=label,area=area,before=before["score"],after=after["score"],
                                 flags=after["flags"],result=paired))
    finally:
        local.close()
    log("preparation",runs=local.preparation)
    differences=[r for r in decisions if r["model_gap"] is not None and r["model_gap"]>0]
    complete=[r for r in decisions if r["score"] is not None]
    count=sum(1 for r in complete if max(r["sd"].values())<=.5)
    metrics=dict(source="synthetic regression, not a gold set",projects=len(cases),areas=["idea","pitch"],
                 scored=len(complete),held_without_score=len(decisions)-len(complete),
                 within_sd=count,different_module_medians=len(differences),
                 teams_with_different_medians=len(set(r["team"] for r in differences)),
                 score_counts={a:dict(Counter(str(r["score"]) for r in complete if r["area"]==a)) for a in ("idea","pitch")},
                 threshold=None,official_disagreement_rate=None,gold_spearman=None,bias=bias,decisions=decisions)
    log("metrics",metrics=digest(metrics))
    records=verify(folder/"quality.jsonl",mark,log.head)
    accepted=[r for r in records if r["event"]=="accepted"]
    save(folder/"quality.json",dict(metrics=metrics,freeze=mark,head=log.head,
                elapsed_seconds=round(perf_counter()-start,2),records=len(records),
                accepted=len(accepted),prompt_tokens=sum(r["usage"]["prompt_tokens"] for r in accepted),
                passage_reads=sum(r["usage"]["passages"] for r in accepted)))
    check_outputs(folder)
    return metrics


if __name__=="__main__":
    if len(sys.argv)!=2 or not os.getenv("WS_MODELS"):
        raise SystemExit("Set WS_MODELS, then python validate_cohort.py NEW_DIRECTORY")
    result=execute(Path(sys.argv[1]),Path(os.environ["WS_MODELS"]))
    print({k:v for k,v in result.items() if k not in ("bias","decisions")})

