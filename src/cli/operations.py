"""WS7/8 operator commands. Inputs remain offline. Never publish or award a rank."""
import argparse
from pathlib import Path
from panel import read, write_new, compare_runs
from ws78.handoff import receive, blend_with_live, diagnostic_report, review_queue
from ws78.cohort import check_cohort_outputs
from ws78.clearance import _verify_source_run
from engine.aggregation import require
from engine.content import digest
from engine.scorer import verify


def intake(path):
    return [read(p) for p in sorted(path.glob("*.json"))]


def trace(run, out):
    summary,lock,scores,registry=_verify_source_run(run)
    cards=[]
    for area,row in scores.items():
        cards.append(dict(team=row["team"], area=area, score=row.get("score"),
            rationale=row.get("justification"), flags=row.get("flags"), status=row["status"],
            evidence=[dict(id=k,**registry[k]) for k in row.get("citations",[])],
            centers=row.get("centers"), gap=row.get("model_gap"), eligible_score=row.get("eligible_score")))
    write_new(out,dict(audit_head=summary["head"],freeze=summary["freeze"],models=lock.get("engines"),
                       decisions=cards,advisory_only=True))


def queue(folder, out, limit):
    metrics=check_cohort_outputs(folder)
    payload=read(folder/"cohort.json")
    raw=verify(folder/"cohort.jsonl",payload["freeze"],payload["head"])
    decisions=[x for x in raw if x["event"]=="decision"]
    require(len(decisions)==len(metrics["decisions"]),"Incomplete decisions")
    data=review_queue(decisions,limit)
    write_new(out,dict(**data,source_head=payload["head"],source_freeze=payload["freeze"],
                       scope="Routing only. Source decisions remain unchanged."))
    return data


def calibration_pair(a,b,forms,out):
    first=diagnostic_report(a,forms)
    second=diagnostic_report(b,forms)
    change=compare_runs(first,second)
    require(change["baseline"]!=change["candidate"],"Identical candidate input")
    write_new(out,dict(baseline=first,candidate=second,comparison=change,
              advisory_only=True,sign_off=None))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task",choices=["receive","live-blend","trace","queue","calibration-pair","week-check","cards","ai-total"])
    parser.add_argument("source",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--spec",type=Path)
    parser.add_argument("--ballots",type=Path)
    parser.add_argument("--limit",type=float)
    parser.add_argument("--tolerance",type=float)
    args=parser.parse_args()
    try:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        if args.task=="ai-total":
            from ws78.handoff import ai_totals
            write_new(args.output,ai_totals(read(args.source)))
        if args.task=="week-check":
            from ws78.verification import later
            later(args.source,args.output,args.tolerance)
        if args.task=="trace":
            trace(args.source,args.output)
        if args.task=="cards":
            from ws78.cards import export_cards
            export_cards(args.source,args.output)
        if args.task=="queue":
            q=queue(args.source,args.output,args.limit)
            print("Review items",q["items"],"above threshold",q["above_threshold"])
        if args.task=="receive":
            require(args.spec is not None,"Provide ballot file")
            print(receive(args.source,args.spec,args.output))
        if args.task in ("live-blend","calibration-pair"):
            require(args.ballots and args.ballots.is_dir(),"Ballot folder required")
            votes=intake(args.ballots)
            if args.task=="live-blend":
                write_new(args.output,blend_with_live(read(args.source),votes))
            else:
                require(args.spec is not None,"Provide candidate matrix")
                calibration_pair(read(args.source),read(args.spec),votes,args.output)
        print("Saved",args.output)
    except (KeyError,ValueError,TypeError,AttributeError,OSError) as exc:
        parser.error("Held for review. "+str(exc))
