"""Extract reviewed blind inputs and rank a frozen corpus. Never runs a team's code."""
import argparse
from pathlib import Path
import os
from engine.content import (compare, slides, transcribe, search, embeddings, item,
                            file_hash, screen, digest)
from engine.pilot import save,provisioned
from engine.aggregation import team_id,require
from panel import read
from ws78.handoff import preflight

def prepare(source,out,models):
    config=read(source/"submission.json")
    team_id(config["team"])
    require(config.get("anonymization_verified") is True,"WS2 clearance required")
    require(isinstance(config["flags"],list) and all(isinstance(s,str) for s in config["flags"]),
            "Supply the upstream review flags")
    provisioned(models)
    flags=set(config["flags"])
    deck,f=slides(source/"deck.pdf")
    flags.update(f)
    recording=source/config["recording"]
    require(recording.resolve().parent==source.resolve(),"Recording must be inside the bundle")
    transcript,media,f=transcribe(recording,models/"whisper",language=config.get("language"))
    flags.update(f)
    if transcript:flags.add("verify_transcript")
    ev={**deck,**transcript}
    readme=source/"README.md"
    if readme.is_file():
        try:
            for i,line in enumerate(readme.read_text(encoding="utf-8-sig").splitlines(),1):
                if line.strip():ev["RDM"+str(i)]=item("readme",f"README.md:L{i}",line)
        except UnicodeError:
            flags.add("unreadable_readme")
    observations=config.get("observations",{})
    for k,v in observations.items():
        require(k not in ev and v["kind"] in {"demo","test","code"},"Invalid independent evidence")
        ev[k]=item(**v)
    flags.update(screen(ev))
    refs=read(source/"references.json")
    query=config["summary"]
    vectors=embeddings([query]+[r["summary"] for r in refs],models/"encoder")
    hits=search(query,refs,vectors)
    for ref in hits:
        k=ref["id"]
        require(k not in ev,"Repeated evidence ID")
        ev[k]=item("reference","references.json:"+k,ref["summary"])
    claims=config.get("claims",[])
    checks=compare(claims,ev)
    if not claims:
        flags.add("claims_not_checked")
    bundle=dict(team=config["team"],flags=sorted(flags),evidence=ev,claims=claims,
                verified=config.get("verified",{}),disagreement_limit=config.get("disagreement_limit"))
    bundle,inventory=preflight(bundle)
    out.mkdir(exist_ok=False,parents=True)
    save(out/"coverage.json",inventory)
    save(out/"blind-bundle.json",bundle)
    save(out/"claims.json",checks)
    save(out/"media.json",dict(audio=transcript,deck=deck,metadata=media))
    save(out/"similar-projects.json",dict(query=query,hits=hits,corpus_sha256=digest(refs)))
    save(out/"input-digests.json",{p.name:file_hash(p) for p in source.iterdir() if p.is_file()})
    return bundle


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    if not os.getenv("WS_MODELS"):parser.error("WS_MODELS must point at the pinned model directory")
    try:
        result=prepare(args.source,args.output,Path(os.environ["WS_MODELS"]))
        print("Prepared",result["team"],"with flags",result["flags"])
    except (OSError,KeyError,ValueError,TypeError) as exc:parser.error("Hold for review. "+str(exc))

