"""Non-scoring counterfactual. Preserve v1's exact prompt, grammar, weights and sampler."""
from pathlib import Path
import copy, os, json
from engine.pilot import load,save,provisioned
from engine.content import digest,canonical,file_hash
from engine.scorer import verify

def probe(folder,models_dir):
    from llama_cpp import Llama,LlamaGrammar
    spec=load(folder/"original.lock.json")
    summary=load(folder/"original-summary.json")
    assert digest(spec)==summary["freeze"]
    rows=verify(folder/"original-audit.jsonl",summary["freeze"],summary["head"])
    paths=provisioned(models_dir)
    config=spec["settings"]
    result=[]
    for model,path in paths.items():
        assert file_hash(path)==spec["engines"][model]
        bot=Llama(model_path=str(path),verbose=False,**{k:config[k] for k in ("n_ctx","n_threads","seed","n_gpu_layers")})
        try:
            for p in (r for r in rows if r["event"]=="prompt"):
                req=p["request"]
                for condition in ("intact","masked","reordered"):
                    data=json.loads(req["user"])
                    if condition=="masked":
                        data["evidence"]={key:[v[0],"[removed]"] for key,v in data["evidence"].items()}
                        data["claim_checks"]=[]
                    if condition=="reordered":
                        for field in ("primary","independent"):
                            data[field]=data[field][::-1]
                    user=canonical(data)
                    if condition=="intact":assert user==req["user"]
                    end="<|im_end|>\n"
                    prompt=("<|im_start|>system\n"+req["system"]+end+
                         "<|im_start|>user\n"+user+end+"<|im_start|>assistant\n"+
                         ("<think>\n\n</think>\n\n" if model=="qwen3" else ""))
                    bot.reset()
                    reply=bot(prompt,grammar=LlamaGrammar.from_string(p["grammar"],verbose=False),
                               temperature=0,max_tokens=config["max_tokens"],seed=config["seed"],repeat_penalty=1.0)
                    raw=reply["choices"][0]["text"]
                    reference=next(r["raw"] for r in rows if r["event"]=="accepted"
                                   and r["model"]==model and r["area"]==p["area"])
                    row=dict(model=model,area=p["area"],condition=condition,raw=raw,
                             equals_original=raw==reference,prompt=prompt,grammar=p["grammar"],
                             model_sha=spec["engines"][model],usage=reply["usage"])
                    print(model,p["area"],condition,raw,flush=True)
                    result.append(row)
        finally:bot.close()
    return result

if __name__=="__main__":
    import sys
    source=Path(__file__).resolve().parents[2]/"archive/diagnostics"
    target=Path(sys.argv[1] if len(sys.argv)>1 else "probe-run.json")
    if target.exists():raise FileExistsError("Choose a new diagnostic report")
    save(target,probe(source,Path(os.environ["WS_MODELS"])))

