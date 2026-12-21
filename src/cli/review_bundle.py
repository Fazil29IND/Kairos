"""Run WS7 and the WS8 harness over one prepared blind evidence bundle. Advisory use only."""
from pathlib import Path
import argparse, json, os
from engine.content import compare, digest, file_hash, screen
from engine.scorer import manifest, freeze, Audit, verify, Local, score
from engine.pilot import provisioned, MODEL_SHA, save
from engine.aggregation import team_id, require, number
from ws78.handoff import preflight,review_queue
from ws78.evidence_roles import EvidenceRoles,reader_spec


def read_bundle(path):
    def unique(pairs):
        require(len(pairs)==len(dict(pairs)),"Duplicate bundle key")
        return dict(pairs)
    b=json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=unique)
    team_id(b["team"])
    require(isinstance(b["flags"],list) and all(isinstance(x,str) for x in b["flags"]),"Check flags")
    require(isinstance(b["evidence"],dict) and isinstance(b["claims"],list),"Invalid bundle")
    limit=b["disagreement_limit"]
    require(limit is None or number(limit,0,4),"Use a policy limit in rubric points or null")
    return b


def run(b, destination, backend, spec):
    b,inventory=preflight(b)
    spec=dict(spec,reader=reader_spec(backend))
    destination.mkdir(exist_ok=False,parents=True)
    locked=freeze(destination/"review.lock.json",spec)
    audit=Audit(destination/"audit.jsonl",locked)
    evidence=b["evidence"]
    claims=compare(b["claims"],evidence)
    flags=set(b["flags"]+screen(evidence))
    audit("input",bundle=digest(b),claims=claims,flags=sorted(flags))
    decisions={area:score(b["team"],area,evidence,claims,backend,audit,
                          disagreement=b["disagreement_limit"],upstream=sorted(flags),verified=b.get("verified"))
               for area in ("idea","pitch")}
    queue=review_queue(list(decisions.values()),b["disagreement_limit"])
    save(destination/"review-queue.json",queue)
    save(destination/"coverage.json",inventory)
    save(destination/"claims.json",claims)
    save(destination/"scores.json",decisions)
    audit("exports",outputs={name:file_hash(destination/name) for name in
          ("coverage.json","scores.json","claims.json","review-queue.json")})
    records=verify(destination/"audit.jsonl",locked,audit.head)
    save(destination/"summary.json",dict(freeze=locked,head=audit.head,
         verified_records=len(records),event_ranking=None))
    return decisions


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("new_folder",type=Path)
    args=p.parse_args()
    if not os.getenv("WS_MODELS"):
        p.error("Set WS_MODELS to a verified local model directory")
    b=read_bundle(args.input)
    paths=provisioned(Path(os.environ["WS_MODELS"]))
    spec=manifest(MODEL_SHA,{"disagreement_limit":b["disagreement_limit"],"mode":"advisory review"})
    spec["input_sha256"]=file_hash(args.input)
    spec["runner_sha256"]=file_hash(Path(__file__))
    backend=EvidenceRoles(paths)
    try:
        scored=run(b,args.new_folder,backend,spec)
        for area,row in scored.items():
            print(area,row["status"],row["flags"])
    finally:
        backend.close()

