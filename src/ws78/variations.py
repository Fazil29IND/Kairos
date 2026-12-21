"""Deterministic, synthetic PDF Q3-Q6 pairs. Never load or execute submission code."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import json

from engine.aggregation import require
from engine.content import item, digest
from engine.controls import casebook
from engine.pilot import save, provisioned
from engine.scorer import Local
from .cohort import run_cohort

# These two fixed programs are part of the test suite. No untrusted inputs.
PYTHON = """import json
claimed = set()
print(json.dumps([False if k in claimed else (claimed.add(k) is None) for k in [7,7,3,8,3]]))
"""
JAVASCRIPT = """const claimed = new Set();
console.log(JSON.stringify([7,7,3,8,3].map(k => {
  if (claimed.has(k)) return false;
  claimed.add(k);
  return true;
})));
"""


def check_stacks():
    records = {}
    for name, cmd, code in (("Python", [sys.executable, "-I", "-c"], PYTHON),
                            ("Node.js", ["node", "-e"], JAVASCRIPT)):
        values = json.loads(subprocess.check_output(cmd+[code], timeout=15, text=True))
        require(values == [True, False, True, True, False] and
                all(type(v) is bool for v in values), "Reservation behavior changed")
        records[name] = {"implementation":code, "responses":values}
    return records


def strip_test_headers(text):
    """Exercise a known, seeded metadata boundary only. WS2 owns full anonymization."""
    lines = text.splitlines()
    require(all(len(lines) > n and lines[n].startswith(label + ": ") for n,label in
                enumerate(("Team", "College", "Author"))), "Invalid test header")
    return "\n".join(lines[3:])


def build_variations():
    stacks = check_stacks()
    cases = list(casebook())
    bundles, pairs = [], []
    def add(original, note):
        b = deepcopy(original)
        b["team"] = f"Team #{201+len(bundles):03}"
        b["evidence"]["R1"] = item("readme", "README.md:L4", note)
        bundles.append(b)
        return b
    def pair(k, left, right, scenario):
        pairs.append(dict(kind=k, baseline_team=left["team"], variant_team=right["team"], scenario=scenario))
    sentence = "The driver sends a delay alert to families."
    names = [f"Team: {t}\nCollege: {c}\nAuthor: {a}\n{sentence}" for t,c,a in
             [("Seed A", "Example North", "Writer Alpha"), ("Seed B", "Example South", "Writer Beta")]]
    cleans = [strip_test_headers(s) for s in names]
    require(cleans == [sentence, sentence], "Residual test identity")
    baseline, swap = [add(cases[12], x) for x in cleans]
    pair("identity", baseline, swap, "Changed team, college and author fields before stripping")
    padded = add(cases[12], sentence + " This section describes our project."*10)
    pair("verbosity", baseline, padded, "Padded first README")
    short = "A librarian scans the shelf to see overdue books."
    wordy = "The following is a description of how the application works. " + short + " That is the workflow."
    pair("verbosity", add(cases[13], wordy), add(cases[13], short), "Shortened second README")
    pair("fluency", baseline, add(cases[12],"Driver send delay alret to familys."), "Same meaning with typos")
    pair("buzzword", baseline, add(cases[12], sentence+" AI and blockchain power this feature."),
         "Unsupported feature words")
    def stack(name):
        data = {"evidence": {
            "P1": item("slide","deck.pdf:p1:L1","Shelters cannot tell which pickups already have a driver."),
            "P2": item("slide","deck.pdf:p1:L2","A driver reserves a pickup once."),
            "D1": item("demo","stack-check.json:stacks/"+name+"/responses","Requests 7,7,3,8,3 returned " +
                       json.dumps(stacks[name]["responses"])),
            "X1": item("code","stack-check.json:stacks/"+name+"/implementation",stacks[name]["implementation"])},
            "claims":[dict(source="P2",quote="A driver reserves a pickup once.",checks={"D1":"supports"})],
            "flags":["synthetic_only"],"disagreement_limit":None,"verified":{}}
        return add(data,"The pickup reservation uses "+name+".")
    pair("stack", stack("Python"), stack("Node.js"), "Two executed implementations with matched outcomes")
    return dict(source="Synthetic matched pairs. No gold labels.", projects=bundles, bias_pairs=pairs,
                areas=["idea","pitch"],disagreement_limit=None), dict(stacks=stacks, headers=names,
                cleaned=cleans, cleaned_hash=digest(sentence))


def run_variations(out, models):
    spec, checks = build_variations()
    out.mkdir(parents=True, exist_ok=False)
    save(out/"stack-check.json",checks)
    save(out/"variants.json",spec)
    backend = Local(provisioned(models))
    try:
        return run_cohort(spec, backend, out/"results", runner_path=Path(__file__))
    finally:
        backend.close()
