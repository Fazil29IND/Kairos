"""WS7 evidence coverage and WS8 file-based handoff to the judge application."""
from copy import deepcopy
import re
from pathlib import Path
from statistics import median
from engine.aggregation import require, number, team_id, judge_id, validate_live, normalize
from engine.content import compare, digest
from engine.scorer import AREAS
from engine.event import evaluate
from panel import read, write_new


def ai_totals(matrix):
    """T8.2 before any judge ballot exists. Require complete, eligible, cited AI outputs."""
    weights=matrix["policy"]["weights"]
    raw={}
    refs={}
    for row in matrix["projects"]:
        t=row["team"]
        team_id(t)
        require(t not in raw and set(row["modules"])==set(AREAS),"Duplicate team or missing module")
        raw[t],refs[t]={},{}
        for area,module in row["modules"].items():
            status=module["status"]
            require(status in ("reviewed","advisory") and module.get("decision")!="override",
                    "Use eligible original model results")
            value=module["score"]
            require(number(value,1,5) and module.get("raw_score",value)==value
                    and module.get("eligible_score",value)==value,"Held or modified AI score")
            require(not module.get("flags") and (status!="advisory" or not module.get("raw_flags")),
                    "Unresolved flags cannot enter totals")
            require(module.get("team",t)==t and module.get("area",area)==area,"Module mismatch")
            require(isinstance(module["justification"],str) and module["justification"].strip() and
                    module.get("confidence") in ("low","medium","high"),"Incomplete justification")
            keys=module["citations"]
            require(isinstance(keys,list) and keys and all(isinstance(key,str) and key in row["evidence"] and
                 all(isinstance(row["evidence"][key].get(k),str) and row["evidence"][key][k].strip()
                     for k in ("kind","where","text")) for key in keys),"Unresolved citation")
            raw[t][area]=value
            refs[t][area]=keys
    totals=normalize(raw,weights)
    return dict(advisory_only=True,weights=weights,source_digest=digest(matrix),raw=raw,
                citations=refs,results=totals,method="per-module midrank percentiles",event_ranking=None)


def coverage(evidence, claims):
    """Inventory every source span. Unlinked text is a review candidate, never invented proof."""
    rows = compare(claims, evidence)
    by_source = {}
    for row in rows:
        key = (row["source"], row["quote"])
        require(key not in by_source, "Combine checks for the same quote before scoring")
        by_source[key] = row
    pending = []
    for key, value in evidence.items():
        if value["kind"] not in ("slide","transcript","readme"):
            continue
        text = value["text"]
        mask = [False] * len(text)
        for src, quote in by_source:
            if key == src:
                for hit in re.finditer(re.escape(quote), text):
                    mask[hit.start():hit.end()] = [True] * len(quote)
        # Break only on covered spans and sentence boundaries. Preserve original offsets.
        remains = "".join("\x00" if used else ch for ch, used in zip(text,mask))
        for segment in re.finditer(r"[^\x00]+", remains):
            for part in re.finditer(r".+?(?:[.!?]+(?=\s|$)|$)", segment.group(), re.S):
                phrase = part.group().strip()
                if not any(c.isalnum() for c in phrase):
                    continue
                offset = segment.start()+part.start()+part.group().index(phrase)
                pending.append(dict(source=key,where=value["where"],offset=offset,quote=phrase))
    return {"checked":rows,"unlinked_spans":pending,
            "unresolved":[{"source":r["source"],"quote":r["quote"],"where":r["locators"][r["source"]]}
                          for r in rows if r["review"]],
            "requires_review":bool(pending) or any(r["review"] for r in rows) or not rows}


def preflight(bundle):
    b=deepcopy(bundle)
    inventory=coverage(b["evidence"],b.get("claims",[]))
    if inventory["unlinked_spans"]:
        b["flags"]=sorted(set(b["flags"])|{"unlinked_source_text"})
    return b,inventory


def review_queue(decisions, limit):
    require(limit is None or number(limit,0,4),"Invalid model threshold")
    seen=set()
    queue=[]
    for row in decisions:
        team_id(row["team"])
        key=row["team"],row["area"]
        require(key not in seen and row["area"] in AREAS, "Unknown or duplicate area")
        seen.add(key)
        gap=row.get("model_gap")
        require(gap is None or number(gap,0,4),"Invalid model gap")
        flags=set(row.get("flags",[]))
        if limit is not None and gap is not None and gap>limit:
            flags.add("model_disagreement")
        if gap is not None and gap>0:
            flags.add("different_model_medians")
        if row.get("score") is None:
            flags.add("missing_score")
        if flags or row.get("status")=="review":
            queue.append(dict(team=key[0],area=key[1],gap=gap,
                              exceeds_limit=None if limit is None or gap is None else gap>limit,
                              flags=sorted(flags),citations=row.get("citations",[]),
                              score=row.get("score"),reason=row.get("justification"),status="review"))
    return {"disagreement_limit":limit,"rows":queue,"input_digest":digest(decisions),
            "items":len(queue),"above_threshold":sum(x["exceeds_limit"] is True for x in queue)
            if limit is not None else None}


def validate_ballot(matrix, ballot):
    """Recheck downloaded HTML form data against the receiving application's records."""
    team_id(ballot["team"])
    judge_id(ballot["judge"])
    rows=[x for x in matrix["projects"] if x["team"]==ballot["team"]]
    require(len(rows)==1,"Unknown or duplicate team")
    pitch=rows[0]["modules"]["pitch"]
    require(pitch.get("status")=="reviewed","Pitch must be cleared for comparison")
    refs=pitch.get("citations")
    require(isinstance(refs,list) and refs and all(r in rows[0]["evidence"] and all(
        isinstance(rows[0]["evidence"][r].get(k),str) and rows[0]["evidence"][r][k].strip()
        for k in ("kind","where","text")) for r in refs),"Missing pitch evidence")
    return validate_live(ballot,pitch["score"],matrix["policy"]["gap_limit"])


def receive(matrix_path, ballot_path, folder):
    matrix,ballot=read(matrix_path),read(ballot_path)
    record=validate_ballot(matrix,ballot)
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(record["team"][-3:]+"-"+record["judge"]+"-pitch.json")
    write_new(dest,{"record":record,"matrix_digest":digest(matrix),"ballot_digest":digest(ballot)})
    return dest


def blend_with_live(matrix, records):
    """Join validated live observations to a complete seven-area panel. Never invent votes."""
    data=deepcopy(matrix)
    roster={r["team"]:r for r in data["projects"]}
    require(len(roster)==len(data["projects"]),"Duplicate team in event")
    seen=set()
    for entry in records:
        record=validate_ballot(matrix,entry["record"])
        require(entry["matrix_digest"]==digest(matrix) and entry["ballot_digest"]==digest(record),
                "Ballot or event changed")
        team,j=record["team"],record["judge"]
        require((team,j) not in seen,"Duplicate ballot")
        seen.add((team,j))
        row=roster[team]
        require(j in row["judges"],"Unknown judge for team")
        votes=row["judges"][j]
        require("pitch" not in votes or votes["pitch"]==record["pitch"],"Pitch score conflict")
        votes["pitch"]=record["pitch"]
        reasons=row.setdefault("reasons",{}).setdefault(j,{})
        require(not reasons.get("pitch") or reasons["pitch"]==record["reason"],"Pitch reason conflict")
        reasons["pitch"]=record["reason"]
    require(seen and seen=={(t,j) for t,r in roster.items() for j in r["judges"]},
            "Live ballots missing from roster")
    return {"advisory_only":True,"result":evaluate("blend",data),
            "delivery_observations":[{k:x["record"][k] for k in
              ("team","judge","delivery","timestamp","justification")} for x in records],
            "matrix_digest":digest(matrix),"records_digest":digest(records)}


def diagnostic_report(matrix, ballots):
    from panel import assemble,panel_report
    result=panel_report(matrix,ballots)
    details=[]
    for row in assemble(matrix,ballots)["projects"]:
        for area in AREAS:
            raw=row["modules"][area]
            original=raw.get("raw_score",raw["score"])
            require(number(original,1,5) and original==raw["score"] and
                    raw.get("decision")!="override","Calibration needs original AI scores")
            center=median(v[area] for v in row["judges"].values())
            details.append(dict(team=row["team"],area=area,ai=original,judge_median=center,
                                error=original-center,citations=raw["citations"]))
    result["by_absolute_error"]=sorted(details,key=lambda x:-abs(x["error"]))
    return result
