"""Grounding and semantic validation for WS7. No template or example carries a team score."""
from .content import compare,canonical
from .reader import ROLES
from .rubric import RUBRIC,instructions
import math,re

ABSTAIN={"abstain":True}
SCHEMA = {
    "type":"object","additionalProperties":False,
    "required":["score","justification","citations","confidence","readings","basis"],
    "properties":{
        "score":{"type":"integer","minimum":1,"maximum":5},
        "justification":{"type":"string","minLength":1},
        "citations":{"type":"array","minItems":2,"uniqueItems":True,
                     "items":{"type":"string","pattern":"^[A-Z][A-Z0-9]*$"}},
        "confidence":{"enum":["low","medium","high"]},
        "basis":{"type":"object","additionalProperties":{"type":"string"}},
        "readings":{"type":"object","minProperties":1,"additionalProperties":{
            "type":"object","additionalProperties":False,"required":list(ROLES),
            "properties":{k:{"type":"number","minimum":-1.000001,"maximum":1.000001} for k in ROLES}}}
    }}

PLACEHOLDERS={"removed","masked","redacted","unknown","not available","no data","none","n/a","missing","empty",""}
def usable(text):
    t=text.strip(" []()*_-.<>!?").casefold()
    return t not in PLACEHOLDERS and any(x.isalnum() for x in t)

def request(area,evidence,comparisons,verified=None):
    if area not in {"idea","pitch"}:
        raise ValueError("Unknown module")
    for k,v in evidence.items():
        if (not re.fullmatch("[A-Z][A-Z0-9]*",k) or type(v)!=dict
                or set(v)!={"kind","where","text"}
                or not all(isinstance(x,str) and x.strip() for x in v.values())):
            raise ValueError("Invalid evidence")
    # Reject forged or stale derived statuses. Reconstruct from exact supplied source links.
    claims=[]
    for row in comparisons:
        c={k:row[k] for k in ("source","quote","checks")}
        computed=compare([c],evidence)[0]
        if row!=computed:
            raise ValueError("Stale claim ledger")
        if area=="idea" or evidence[c["source"]]["kind"]!="readme":
            claims.append(computed)
    eligible={"slide","transcript"}|({"readme"} if area=="idea" else set())
    independent={"demo","code","test"} if area=="idea" else {"demo"}
    primary=sorted(k for k,v in evidence.items() if v["kind"] in eligible and usable(v["text"]))
    proofs=sorted(k for k,v in evidence.items() if v["kind"] in independent and usable(v["text"]))
    annotations={} if verified is None else dict(verified)
    for label,k in annotations.items():
        allowed={"limit":{"slide","transcript"},"baseline":{"test"},"replication":{"test"},"exception":{"demo"}}
        if (label not in allowed or k not in evidence or evidence[k]["kind"] not in allowed[label]
                or not usable(evidence[k]["text"])):
            raise ValueError("Invalid trusted finding")
        if label in {"baseline","exception"} and not any(
              c["status"]=="supported" and c["checks"].get(k)=="supports" for c in claims):
            if label=="baseline" and area=="pitch":
                continue
            raise ValueError("Finding lacks a support link")
    if ("replication" in annotations and ("baseline" not in annotations or
        evidence[annotations["replication"]]["where"]==evidence[annotations["baseline"]]["where"])):
        raise ValueError("Replication needs an independent run")
    if len(set(annotations.values()))!=len(annotations):
        raise ValueError("Reused verified evidence")
    return dict(area=area,evidence=evidence,primary=primary,independent=proofs,claims=claims,
                verified=annotations,system=instructions(area),temperature=0)


def make_response(req,readings):
    """Project qualitative findings onto a visible candidate rubric. All roles can differ by model."""
    area=req["area"]
    ev=req["evidence"]
    checks=req["claims"]
    trusted=req["verified"]
    if not req["primary"] or not req["independent"]:
        return ABSTAIN.copy()
    if set(readings)!=set(req["primary"]):
        raise ValueError("Incomplete model reading")
    parts={k:[] for k in ROLES}
    withheld={c["source"] for c in checks if c["status"]!="supported"}
    for k in readings:
        if re.search(r"\b(?:AI|blockchain)\b",ev[k]["text"],re.I) and not any(
               c["source"]==k and c["status"]=="supported" and
               re.search(r"\b(?:AI|blockchain)\b",c["quote"],re.I) for c in checks):
            withheld.add(k)
    for k,row in readings.items():
        if set(row)!=set(ROLES) or not all(type(v) in (int,float) and math.isfinite(v)
                         and abs(v)<=1.000001 for v in row.values()):
            raise ValueError("Invalid role similarity")
        if k in withheld:
            continue
        best=max(row.values())
        if best<=0 or sum(v==best for v in row.values())!=1:
            continue
        role=max(row,key=row.get)
        parts[role].append(k)
    def strongest(keys,role):
        # Break ties using source location, independent of ID or insertion order.
        return min(keys,key=lambda k:(-readings[k][role],ev[k]["where"],ev[k]["text"]))
    if not any(parts.values()):
        return ABSTAIN.copy()
    basis={}
    for role in ("problem","action","outcome"):
        if parts[role]:
            basis[role]=strongest(parts[role],role)
    if not basis:
        basis["slogan"]=strongest(parts["slogan"],"slogan")
    direct=[]
    for c in checks:
        if c["source"] in readings and c["status"]=="supported":
            for key,status in c["checks"].items():
                if status=="supports" and key in req["independent"]:
                    direct.append((c["source"],key))
    direct.sort(key=lambda pair:(ev[pair[0]]["where"],ev[pair[1]]["where"]))
    if direct:
        basis["claim"],basis["observation"]=direct[0]
    else:
        relevant=sorted(k for c in checks for k in c["checks"] if k in req["independent"])
        if not relevant:
            return ABSTAIN.copy()
        basis["observation"]=relevant[0]
    if any(c["review"] for c in checks):
        for c in checks:
            if c["review"] and c["source"] in readings:
                basis["unresolved"]=c["source"]
                break
    has_problem="problem" in basis
    has_action="action" in basis
    level=1
    if has_problem or has_action or direct:
        level=2
    if area=="pitch" and has_problem and has_action:
        def position(k):
            return tuple(float(n) for n in re.findall(r"\d+(?:\.\d+)?",ev[k]["where"]))
        # Check narrative order only within comparable artifacts, never by ID order.
        pairs=[(p,a) for p in parts["problem"] for a in parts["action"]
               if ev[p]["kind"]==ev[a]["kind"] and position(p) and position(p)<position(a)]
        if pairs:
            p,a=min(pairs,key=lambda pair:(-readings[pair[0]]["problem"]-readings[pair[1]]["action"],
                      ev[pair[0]]["where"],ev[pair[1]]["where"]))
            basis["problem"],basis["action"]=p,a
    if has_problem and has_action and direct:
        level=3
        if area=="idea" and "baseline" in trusted:
            basis["baseline"]=trusted["baseline"]
            level=4
            if "replication" in trusted and "limit" in trusted:
                basis.update(replication=trusted["replication"],limit=trusted["limit"])
                level=5
        if area=="pitch" and all(not c["review"] for c in checks) and "limit" in trusted:
            basis["limit"]=trusted["limit"]
            level=4
            if "exception" in trusted and any(k!=trusted["exception"] for _,k in direct):
                basis["exception"]=trusted["exception"]
                level=5
    # A reference, whether similar or unrelated, can never be the proof for a score.
    for role in ("baseline","exception"):
        if role in basis:
            basis[role+"_claim"]=next(c["source"] for c in checks if c["checks"].get(basis[role])=="supports")
    if area=="pitch" and level>=4:
        for i,c in enumerate(checks):
            basis[f"source{i}"]=c["source"]
            basis[f"demo{i}"]=next(k for k,s in c["checks"].items() if ev[k]["kind"]=="demo" and s=="supports")
    refs=list(dict.fromkeys(basis.values()))
    why=RUBRIC[area][level-1][0]
    if level==2:
        absent=[]
        if not has_problem:absent.append("a clear need")
        if not has_action:absent.append("a concrete action")
        if not direct:absent.append("an independently supported result")
        why="The evidence reader could not establish "+", ".join(absent)+"."
    if area=="pitch" and level>=3:
        why+=" The problem precedes an action in the cited material." if pairs else " Check the sequence across sources."
    descriptors=[]
    for label,k in basis.items():
        if label in {"problem","action","outcome","slogan","observation","unresolved",
                     "replication","limit","baseline","exception"}:
            descriptors.append(f"{label} [{k}]")
    why+=" Evidence used for "+", ".join(descriptors)+"."
    if "unresolved" in basis:
        why+=" The unresolved claim received no credit."
    return dict(score=level,justification=why,citations=refs,basis=basis,readings=readings,
                confidence="low" if not direct or "unresolved" in basis else "medium")


def validate_object(x,req):
    from jsonschema import Draft202012Validator
    if isinstance(x,dict) and set(x)=={"abstain"} and x["abstain"] is True:
        return None
    if not Draft202012Validator(SCHEMA).is_valid(x) or type(x["score"])!=int:
        raise ValueError("Invalid score schema")
    # Recompute all links, rationale and score. Valid-looking IDs alone are insufficient.
    if canonical(x)!=canonical(make_response(req,x["readings"])):
        raise ValueError("Score or evidence not supported by recorded findings")
    if not set(x["citations"]).intersection(req["independent"]) or not set(x["citations"]).intersection(req["primary"]):
        raise ValueError("Missing a source or proof")
    return {**x,"resolved":[{"id":k,**req["evidence"][k]} for k in x["citations"]]}

