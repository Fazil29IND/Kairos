"""Optional public downloads for live inference. Only run explicitly."""
from pathlib import Path
import argparse
import shutil
from urllib.request import urlopen
from engine.content import file_hash
from engine.pilot import MODEL_SHA

files = [
 ("unsloth/Qwen3-0.6B-GGUF","50968a4468ef4233ed78cd7c3de230dd1d61a56b",
  {"qwen3": ("Qwen3-0.6B-Q4_0.gguf","Qwen3-0.6B-Q4_0.gguf")}),
 ("bartowski/SmolLM2-360M-Instruct-GGUF","7be6f65f1db715fe5dc5a4634c0d459b4eed42ec",
  {"smollm2":("SmolLM2-360M-Instruct-Q4_K_M.gguf","smol/SmolLM2-360M-Instruct-Q4_K_M.gguf")}),
 ("SYSTRAN/faster-whisper-tiny","d90ca5fe260221311c53c58e660288d3deb8d356",
  {key:(key.split("/",1)[1],key) for key in MODEL_SHA if key.startswith("whisper/")}),
 ("sentence-transformers/all-MiniLM-L6-v2","1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
  {key:(("onnx/" if key.endswith(".onnx") else "")+key.split("/",1)[1],key)
   for key in MODEL_SHA if key.startswith("encoder/")})]


def prepare(folder):
    for repo,rev,entries in files:
        for key,(src,dst) in entries.items():
            p=folder/dst
            if p.exists():
                if file_hash(p) != MODEL_SHA[key]:
                    raise ValueError("Existing file has a different digest: "+dst)
                print("Verified",dst)
                continue
            p.parent.mkdir(parents=True,exist_ok=True)
            partial=p.with_name(p.name+".download")
            print("Retrieving",src,flush=True)
            with urlopen(f"https://huggingface.co/{repo}/resolve/{rev}/{src}?download=true",
                         timeout=180) as response, partial.open("xb") as out:
                shutil.copyfileobj(response,out,1<<20)
            if file_hash(partial)!=MODEL_SHA[key]:
                raise ValueError("Download failed verification: "+dst)
            partial.rename(p)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    prepare(parser.parse_args().directory)

