"""Two independent, temperature-zero language-model readers.

Each generative model compares its next-token logits for each passage with the
same model's responses to fixed role examples. No score token, citation menu,
team ID, per-project labels or judge rating is present in the inference input.
"""
from .content import file_hash, canonical, digest
from .rubric import instructions

EXAMPLES = {
    "problem": [
        "Students miss deadlines because assignment updates are hard to find.",
        "Visitors cannot find an accessible entrance.",
        "Local merchants spend hours sorting orders by hand.",
        "Bus drivers struggle to read directions at night.",
        "Missing address labels delay deliveries to residents.",
        "People in remote villages lose access to classes when mobile data fails."],
    "action": [
        "A passenger taps a stop and sees the next departure.",
        "The resident uploads a photo and receives a repair date.",
        "A dispatcher accepts a request and sends it to the closest driver.",
        "The service groups repeated messages into one thread.",
        "A shop owner searches the inventory by name.",
        "An organizer selects a date to see available rooms."],
    "slogan": [
        "Tomorrow starts today.",
        "Dream bigger with our revolutionary platform.",
        "Our vision will transform the world.",
        "Innovation for everyone. Beyond imagination.",
        "The best way to shape the future.",
        "We promise to build an amazing experience."],
    "outcome": [
        "We hope to cut wasted time.",
        "Our target is to reduce wait times for riders.",
        "We want to measure successful requests.",
        "Our app aims to improve outcomes.",
        "The field trial cut late deliveries from six to three.",
        "The pilot measured shorter wait times."]
}
ROLES = tuple(EXAMPLES)
CONFIG = dict(temperature=0, runs_per_model=3, models=2, n_ctx=1024,
              seed=42, n_threads=4, n_threads_batch=4, n_gpu_layers=0)
TASK = "Identify the role of this evidence. Does it describe a problem, a solution, a slogan or an outcome?"


def parts(area, name):
    """The variable part is tokenized separately with special tokens disabled."""
    before=("<|im_start|>system\n"+instructions(area)+"<|im_end|>\n<|im_start|>user\n"+TASK+"\n")
    after=("<|im_end|>\n<|im_start|>assistant\n"+
           ("<think>\n\n</think>\n\n" if name=="qwen3" else "")+"This passage describes")
    return before,after


def unit(x):
    import numpy as np
    scale=np.linalg.norm(x,axis=-1,keepdims=True)
    if not np.isfinite(x).all() or (scale<=0).any():
        raise ValueError("Unusable model response")
    return x/scale


class Local:
    """GGUF inference using the pinned llama-cpp-python 0.3.18 interface."""
    def __init__(self, paths):
        from llama_cpp import Llama
        import numpy as np
        if set(paths)!={"qwen3","smollm2"}:
            raise ValueError("Two model-specific templates required")
        self.models={name:file_hash(p) for name,p in paths.items()}
        self.pool={m:Llama(model_path=str(p),verbose=False,**{k:v for k,v in CONFIG.items()
                        if k not in ("temperature","runs_per_model","models")}) for m,p in paths.items()}
        self.centers={}
        self.preparation=[]
        self.active={}
        self.meter=0

    def response(self, name, area, text):
        import numpy as np
        bot=self.pool[name]
        before,after=parts(area,name)
        # Only reuse the constant system/task prefix. Evaluate every passage anew.
        if self.active.get(name,(None,))[0]!=area:
            bot.reset()
            prefix=bot.tokenize(before.encode(),special=True)
            bot.eval(prefix)
            self.active[name]=(area,len(prefix))
        kept=self.active[name][1]
        dynamic=bot.tokenize(text.encode(),add_bos=False,special=False)
        suffix=bot.tokenize(after.encode(),add_bos=False,special=True)
        if kept+len(dynamic)+len(suffix)>CONFIG["n_ctx"]:
            raise OverflowError("Passage exceeds reviewed context")
        bot.n_tokens=kept
        bot.eval(dynamic+suffix)
        self.meter+=kept+len(dynamic)+len(suffix)
        # Copy before the next decode. No top-k, temperature scaling or sampling.
        return np.ctypeslib.as_array(bot._ctx.get_logits(),shape=(bot.n_vocab(),)).copy()

    def prepare(self,name,area):
        import numpy as np
        if (name,area) not in self.centers:
            start=self.meter
            raw=np.stack([self.response(name,area,t) for r in ROLES for t in EXAMPLES[r]])
            center=raw.mean(0)
            norm=unit(raw-center)
            centroids=unit(np.stack([v.mean(0) for v in np.split(norm,len(ROLES))]))
            self.centers[(name,area)]=(center,centroids)
            from hashlib import sha256
            self.preparation.append(dict(model=name,area=area,examples=len(raw),
                    reference_logits_sha256=sha256(raw.tobytes()).hexdigest(),
                    reference_prompt_tokens=self.meter-start))
        return self.centers[(name,area)]

    def labels(self, name, area, lines):
        center,centroids=self.prepare(name,area)
        start=self.meter
        answers={}
        for key in sorted(lines):
            z=self.response(name,area,lines[key])
            sim=centroids@unit(z-center)
            answers[key]={r:round(float(x),7) for r,x in zip(ROLES,sim)}
        return answers,dict(prompt_tokens=self.meter-start,passages=len(answers),temperature=0)

    def __call__(self, name, run, req):
        from .evaluator import make_response
        if req["temperature"]!=0:
            raise ValueError("Only greedy decoding allowed")
        lines={k:req["evidence"][k]["text"] for k in req["primary"]}
        labels,usage=self.labels(name,req["area"],lines)
        return canonical(make_response(req,labels)),usage

    def close(self):
        for bot in self.pool.values():
            bot.close()

