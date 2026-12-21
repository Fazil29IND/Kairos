"""T7.1. Read supported idea claims both verbatim and in their demonstration context."""
from pathlib import Path
from engine.content import canonical, digest, file_hash
from engine.aggregation import require
from engine.evaluator import make_response
from .grounded import Grounded, reader_spec as version, passage_inputs


def reader_spec(backend):
    description=version(backend)
    if isinstance(backend,Paired):
        description.update(name="paired-idea-v2",resolver_sha256=file_hash(Path(__file__)),
                           rule="Mean per-role cosine over verbatim and supported-context readings")
    return description


def combine_readings(verbatim,context):
    require(set(context)<=set(verbatim),"Unknown contextual passage")
    return {key:({role:round((value+context[key][role])/2,7) for role,value in scores.items()}
                  if key in context else scores) for key,scores in verbatim.items()}


class Paired(Grounded):
    """Never combine model outputs across models or select a view based on its rating."""
    def __call__(self,name,run,req):
        require(req["temperature"]==0,"Temperature must be zero")
        inputs,sources=passage_inputs(req)
        primary={k:req["evidence"][k]["text"] for k in req["primary"]}
        verbatim,usage=self.labels(name,req["area"],primary)
        extra={k:inputs[k] for k in sources}
        context={}
        if extra:
            context,more=self.labels(name,req["area"],extra)
            for key in ("passages","prompt_tokens"):
                usage[key]+=more[key]
        readings=combine_readings(verbatim,context)
        usage.update(demo_context=sources,passages_sha256=digest([primary,extra]),
                     verbatim={k:verbatim[k] for k in sources},contextual=context)
        return canonical(make_response(req,readings)),usage
