"""Run the installed Jupyter acceptance checks in a fresh directory. No event policy inferred."""
import argparse
import asyncio
from pathlib import Path
import os
import sys
import nbformat
from nbclient import NotebookClient
from engine.pilot import save
from engine.content import file_hash
from engine.aggregation import require
from ws78.verification import make_dataset


def execute(root,name,output):
    book=nbformat.read(root/"notebooks"/name,as_version=4)
    NotebookClient(book,timeout=2400,kernel_name="python3",
                   resources={"metadata":{"path":str(root)}}).execute()
    nbformat.validate(book)
    nbformat.write(book,output)


def collect(root,folder,out):
    inputs=["cohort-spec.json","variants/variants.json","variants/stack-check.json","Live_Checks.ipynb"]
    for d in ["paired","cohort","variants/results","variants/paired","prepared","input","paired-review"]:
        inputs.extend(p.relative_to(folder).as_posix() for p in sorted((folder/d).glob("*")) if p.is_file())
    audit={"scope":"Local verification only. SHA-256 content fingerprints.",
           "inputs":{n:file_hash(folder/n) for n in inputs},
           "artifacts":{p.relative_to(out).as_posix():file_hash(p) for p in sorted(out.rglob("*"))
                        if p.is_file() and not p.is_relative_to(folder)},
           "implementation":{p.relative_to(root).as_posix():file_hash(p)
                       for d in ("src","tests","notebooks","forms") for p in sorted((root/d).rglob("*"))
                       if p.suffix in (".py",".ipynb",".html")}}
    save(out/"checksums.json",audit)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--existing",type=Path)
    args=parser.parse_args()
    if sys.platform=="win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    root=Path(__file__).resolve().parents[2]
    out=args.output.resolve()
    folder=args.existing.resolve() if args.existing else out/"inputs"
    if args.existing:
        require((folder/"paired/cohort.json").is_file(),"A complete paired run is required")
    out.mkdir(parents=True,exist_ok=False)
    os.environ.update(WS78_DATA=str(folder),WS78_REPORT=str(out))
    if not args.existing:
        make_dataset(root,folder)
        execute(root,"WS78_Live_Checks.ipynb",folder/"Live_Checks.ipynb")
    execute(root,"WS78_Acceptance.ipynb",out/"WS78_Acceptance.ipynb")
    collect(root,folder,out)
    print("Executed notebook",out/"WS78_Acceptance.ipynb")
    print("Report",out/"report.json")


if __name__=="__main__":
    main()
