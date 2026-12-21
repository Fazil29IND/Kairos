"""Separate a user's problem, a demonstrated operation and ancillary evidence.

The archived engine validates the rubric mapping. This reader stores the raw
cosines and the evidence-eligible role readings separately for every run.
"""
from pathlib import Path
from hashlib import sha256
from engine.reader import Local, ROLES, EXAMPLES, unit
from engine.content import file_hash, digest, canonical
from engine.aggregation import require
from engine.evaluator import make_response
from .paired import reader_spec as prior_spec

# Generic examples of unwanted activity and intended user operations.
# No project IDs, source positions, scores or expected levels appear here.
CONTRAST = {
    "problem": [
        "Office staff buy supplies they already own.",
        "Residents receive the same invoice twice.",
        "Accountants repeatedly review identical receipts.",
        "Families pay for subscriptions they no longer use.",
        "People repeat the same paperwork at every visit.",
        "Employees submit duplicate expenses."],
    "action": [
        "A coordinator posts an announcement and members receive a notification.",
        "Someone submits a document and the app displays a summary.",
        "The user saves a local copy for later.",
        "A customer pins a destination and the map displays nearby options.",
        "A patient changes a booking and the calendar highlights the new time.",
        "A courier sends an arrival message to the recipient."]
}
VIEWS=("In the demo: {quote}","The demonstration shows: {quote} {observation}")


def reader_spec(backend):
    if not isinstance(backend, EvidenceRoles):
        return prior_spec(backend)
    return {"name":"evidence-roles-v3","source_sha256":file_hash(Path(__file__)),
            "contrast":CONTRAST,"contexts":list(VIEWS),
            "context_condition":"one supported whole quote, linked independent demo, no auxiliary role",
            "context_combination":"mean of raw, demo framing, and observation view per role within one model",
            "auxiliary":"verified limit and primary claims linked to baseline, exception or replication",
            "auxiliary_rule":"exclude from core need and action, preserve for rubric levels and citations",
            "contrast_rule":"unlinked problem/action competing with a demonstrated operation",
            "areas":["idea","pitch"]}


def classify_sources(req):
    """Inspect trusted relations only. Never infer proof from words or identifiers."""
    ev=req["evidence"]
    trusted=req.get("verified",{})
    noncore={trusted[x] for x in ("baseline","replication","exception") if x in trusted}
    auxiliary,context={},{}
    by_source={}
    for c in req["claims"]:
        by_source.setdefault(c["source"],[]).append(c)
    for key in req["primary"]:
        rows=by_source.get(key,[])
        if key==trusted.get("limit"):
            auxiliary[key]="declared_limit"
            continue
        if any(r["checks"].get(k)=="supports" for r in rows for k in noncore):
            auxiliary[key]="ancillary_claim"
            continue
        if len(rows)!=1:
            continue
        c=rows[0]
        if c["quote"]!=ev[key]["text"] or c["status"]!="supported" or c["review"]:
            continue
        demos=[d for d,v in c["checks"].items() if v=="supports" and ev[d]["kind"]=="demo"]
        if demos:
            context[key]=sorted(demos,key=lambda k:(ev[k]["where"],ev[k]["text"]))
    return auxiliary,context,set(by_source)


def mean_roles(rows):
    return {role:round(sum(x[role] for x in rows)/len(rows),7) for role in ROLES}


def winner(scores):
    ordered=sorted(scores,key=scores.get,reverse=True)
    return ordered[0] if scores[ordered[0]]>max(0,scores[ordered[1]]) else None


def effective(raw,contrast,expanded,auxiliary,context,linked):
    """Keep exclusions visible and preserve raw vectors in the audit record."""
    out={}
    for k,row in raw.items():
        if k in auxiliary:
            # No vote on a core role from scope, exception or comparative evidence.
            out[k]={role:0.0 for role in ROLES}
        elif k in context:
            out[k]=mean_roles([row,*expanded[k]])
        elif context and k not in linked and winner(row) in ("problem","action"):
            out[k]=contrast[k]
        else:
            out[k]=row
    return out


class EvidenceRoles(Local):
    def __init__(self,paths):
        super().__init__(paths)
        self.dual={}

    def prepare_dual(self,name,area):
        """Two reference sets from the same model. Each role has equal weight in centering."""
        import numpy as np
        key=(name,area)
        if key not in self.dual:
            start=self.meter
            bank={r:np.stack([self.response(name,area,t) for t in EXAMPLES[r]]) for r in ROLES}
            def make(samples):
                center=np.stack([v.mean(0) for v in samples]).mean(0)
                directions=unit(np.stack([unit(v-center).mean(0) for v in samples]))
                return center,directions
            standard=make([bank[r] for r in ROLES])
            for r in CONTRAST:
                bank[r]=np.vstack([bank[r],*[self.response(name,area,t) for t in CONTRAST[r]]])
            contrast=make([bank[r] for r in ROLES])
            self.dual[key]=standard,contrast
            self.preparation.append(dict(model=name,area=area,examples=sum(map(len,bank.values())),
                    reference_logits_sha256=sha256(b"".join(bank[r].tobytes() for r in ROLES)).hexdigest(),
                    reference_prompt_tokens=self.meter-start))
        return self.dual[key]

    def __call__(self,name,run,req):
        require(req["temperature"]==0,"Temperature must be zero")
        area=req["area"]
        bank,extra=self.prepare_dual(name,area)
        start=self.meter
        def cos(z,ref):
            center,directions=ref
            return {r:round(float(v),7) for r,v in zip(ROLES,directions@unit(z-center))}
        auxiliary,context,linked=classify_sources(req)
        raw,contrast,expanded,inputs={},{},{},{}
        for k in sorted(req["primary"]):
            text=req["evidence"][k]["text"]
            z=self.response(name,area,text)
            raw[k]=cos(z,bank)
            contrast[k]=cos(z,extra)
            inputs[k]=[text]
            if k in context:
                observed=" ".join(req["evidence"][d]["text"] for d in context[k])
                lines=[t.format(quote=text,observation=observed) for t in VIEWS]
                inputs[k].extend(lines)
                expanded[k]=[cos(self.response(name,area,t),bank) for t in lines]
        readings=effective(raw,contrast,expanded,auxiliary,context,linked)
        usage=dict(temperature=0,prompt_tokens=self.meter-start,passages=sum(map(len,inputs.values())),
                   passages_sha256=digest(inputs),verbatim=raw,contrast=contrast,contextual=expanded,
                   demo_context=context,excluded_from_core=auxiliary)
        return canonical(make_response(req,readings)),usage
