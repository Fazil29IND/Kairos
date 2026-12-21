"""Operational reader. Keep frozen pilot inference and its archived records reproducible."""
from pathlib import Path

from engine.scorer import Local
from engine.evaluator import make_response
from engine.content import canonical, digest, file_hash
from engine.aggregation import require

PREFIX = "In the demo: "


def passage_inputs(req):
    """Give only an exactly matched and independently demonstrated idea claim its context.

    A prefix indicates provenance, never a role or rating. Partial, disputed,
    unsupported or mixed lines keep the original text. Pitch stays verbatim.
    """
    lines={k:req["evidence"][k]["text"] for k in req["primary"]}
    sources={}
    if req["area"]=="idea":
        for k,text in lines.items():
            rows=[r for r in req["claims"] if r["source"]==k]
            if len(rows)!=1:
                continue
            row=rows[0]
            if row["quote"]!=text or row["status"]!="supported" or row["review"]:
                continue
            demos=sorted(d for d,v in row["checks"].items()
                         if v=="supports" and req["evidence"][d]["kind"]=="demo")
            if demos:
                sources[k]=demos
                lines[k]=PREFIX+text
    return lines,sources


def reader_spec(backend):
    if not isinstance(backend,Grounded):
        return {"name":"original"}
    return {"name":"demonstrated-idea-v1","prefix":PREFIX,
            "source_sha256":file_hash(Path(__file__)),
            "condition":"Whole idea passage, one fully supported quote with demo evidence"}


class Grounded(Local):
    def __call__(self,name,run,req):
        require(req["temperature"]==0, "Temperature must be zero")
        lines,sources=passage_inputs(req)
        labels,usage=self.labels(name,req["area"],lines)
        usage.update(demo_context=sources,passages_sha256=digest(lines))
        return canonical(make_response(req,labels)),usage
