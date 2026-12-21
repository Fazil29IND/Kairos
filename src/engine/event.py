"""T8.3 and T8.5 handoff. Create a new report only after all required inputs validate."""
from pathlib import Path
import argparse
from .scorer import AREAS
from .content import file_hash
from .aggregation import combine, calibrate, require


def evaluate(action, payload):
    require(action in {"calibrate","blend"},"Specify calibrate or blend")
    policy = payload["policy"]
    weights = policy["weights"]
    rows = payload["projects"]
    ai, judges, reasons = {}, {}, {}
    for row in rows:
        t = row["team"]
        require(t not in ai,"Repeated team")
        require(set(row["modules"]) == set(AREAS),"Missing module evidence")
        ai[t] = {}
        registry = row["evidence"]
        for a,output in row["modules"].items():
            require(output.get("status") == "reviewed","Use human-cleared module records")
            require(isinstance(output.get("justification"),str) and output["justification"].strip(),
                    "Missing justification")
            refs = output["citations"]
            require(isinstance(refs,list) and refs and all(isinstance(r,str) and r in registry
                    and all(isinstance(registry[r].get(k),str) and registry[r][k].strip()
                            for k in ("kind","where","text")) for r in refs),"Invalid citation")
            require(output.get("confidence") in ("low","medium","high"),"Missing confidence")
            ai[t][a] = output["score"]
        judges[t] = row["judges"]
        reasons[t] = row.get("reasons",{})
    if action=="calibrate":
        return calibrate(ai,judges,weights)
    return combine(ai,judges,reasons,weights=weights,ai_percent=policy["ai_percent"],
                   gap_limit=policy["gap_limit"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("calibrate","blend"))
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    from json import loads, dumps
    def unique(pairs):
        require(len(pairs)==len(dict(pairs)), "Rejected duplicate key")
        return dict(pairs)
    try:
        payload=loads(args.input.read_text(encoding="utf8"),object_pairs_hook=unique)
        result=evaluate(args.action,payload)
        record={"source_sha256":file_hash(args.input),"action":args.action,
                "advisory_only":True,"policy":payload["policy"],"result":result}
        encoded=dumps(record,ensure_ascii=False,allow_nan=False,indent=2)
        with args.output.open("x",encoding="utf8") as out:
            out.write(encoded+"\n")
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as exc:
        parser.error("Held for review. "+str(exc))


if __name__=="__main__":
    main()

