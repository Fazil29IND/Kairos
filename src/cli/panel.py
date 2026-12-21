"""Collect independent calibration sheets and evaluate one or more frozen candidates."""
from pathlib import Path
import argparse,json
from engine.aggregation import require, team_id, judge_id, scored_row, Hold
from engine.event import evaluate
from engine.content import digest,file_hash


def read(path):
    def unique(pairs):
        require(len(pairs)==len(dict(pairs)), "Duplicate key in input")
        return dict(pairs)
    return json.loads(Path(path).read_text(encoding="utf-8-sig"),object_pairs_hook=unique)


def write_new(path,obj):
    text=json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)
    with Path(path).open("x",encoding="utf8") as f:
        f.write(text+"\n")


def assemble(matrix,forms):
    """Allow one blind assessment per team and judge. No filling missing labels."""
    import copy
    data=copy.deepcopy(matrix)
    rows={x["team"]:x for x in data["projects"]}
    require(len(rows)==len(data["projects"])==10,"Ten distinct gold projects required")
    for p in rows.values():
        require(not p.get("judges"),"Remove placeholders. Independent sheets must be the only ratings")
        p["judges"]={}
    for form in forms:
        t,j=form["team"],form["judge"]
        team_id(t)
        judge_id(j)
        require(t in rows and j not in rows[t]["judges"],"Unknown team or duplicate ballot")
        scored_row(form["ratings"],judge=True)
        require(form["kind"]=="blind_calibration" and set(form["evidence"])==set(form["ratings"]),
                "Use independent blind calibration sheets")
        require(all(isinstance(x,str) and x.strip() for x in form["evidence"].values()),"Evidence note missing")
        rows[t]["judges"][j]=form["ratings"]
    return data


def panel_report(matrix,forms):
    data=assemble(matrix,forms)
    for row in data["projects"]:
        for module in row["modules"].values():
            require(module.get("decision")!="override" and
                    module.get("raw_score",module["score"])==module["score"],
                    "Use original AI scores for calibration")
    report=evaluate("calibrate",data)
    report.update(panel_digest=digest(sorted(forms,key=lambda x:(x["team"],x["judge"]))),
                  weights=data["policy"]["weights"],projects=sorted(x["team"] for x in data["projects"]),
                  project_count=len(data["projects"]),judge_count=len({x["judge"] for x in forms}),
                  evidence_digest=digest({x["team"]:x["evidence"] for x in data["projects"]}),
                  candidate_digest=digest(matrix),advisory_only=True)
    return report


def compare_runs(a,b):
    for field in ("panel_digest","weights","projects","evidence_digest"):
        require(a[field]==b[field],"Cannot compare different test conditions")
    def delta(x,y):
        return None if x is None or y is None else round(y-x,12)
    return dict(baseline=a["candidate_digest"],candidate=b["candidate_digest"],
                overall_delta=delta(a["overall"],b["overall"]),
                area_deltas={k:delta(v,b["criteria"][k]) for k,v in a["criteria"].items()},
                candidate_meets_q2=b["meets_q2"],judge_review_required=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    cal=sub.add_parser("calibrate")
    cal.add_argument("matrix",type=Path)
    cal.add_argument("ballots",type=Path)
    cal.add_argument("output",type=Path)
    diff=sub.add_parser("compare")
    diff.add_argument("baseline",type=Path)
    diff.add_argument("candidate",type=Path)
    diff.add_argument("output",type=Path)
    args=parser.parse_args()
    try:
        if args.action=="calibrate":
            forms=[read(p) for p in sorted(args.ballots.glob("*.json"))]
            from ws78.handoff import diagnostic_report
            report=diagnostic_report(read(args.matrix),forms)
        else:
            report=compare_runs(read(args.baseline),read(args.candidate))
        write_new(args.output,report)
        print("Saved",args.output)
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as exc:
        parser.error("Held for review. "+str(exc))

