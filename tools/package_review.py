"""Rebuild the four-file management package for this recorded review.

Requires local-only run artifacts under ``runs/final-verification/`` and
``runs/diagnosis/`` (excluded from Git) and the archived historical review note
``docs/WS78_Automated_Review.md`` (preserved in tag ``v0.1.0-pilot-baseline``).
"""
from pathlib import Path
import csv
import hashlib
import io
import json
import re
import runpy
import zipfile

BASE = Path(__file__).resolve().parents[1]
RESULT = BASE / "runs/final-verification"


def load(name):
    return json.loads((RESULT / name).read_text(encoding="utf8"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def build():
    for req in (RESULT / "checksums.json", BASE / "runs/diagnosis/report.py", BASE / "runs/diagnosis/brief.py"):
        require(req.is_file(), f"Local-only review asset missing: {req.relative_to(BASE)}. "
                "This packager runs on the full local installation, not a clean GitHub clone.")
    report_md = BASE / "docs/WS78_Automated_Review.md"
    require(report_md.is_file(), "Historical docs/WS78_Automated_Review.md not present. "
            "Restore it temporarily from git tag v0.1.0-pilot-baseline before rebuilding the ZIP.")
    checks = load("checksums.json")
    for section, folder in (("implementation", BASE), ("artifacts", RESULT), ("inputs", RESULT / "inputs")):
        for name, expected in checks[section].items():
            p = (folder / name).resolve()
            require(p.is_relative_to(folder) and hashlib.sha256(p.read_bytes()).hexdigest() == expected,
                    f"Verification failed for {name}")
    rows = load("all-comparisons.json")
    previous = json.loads((BASE / "runs/review-verified/all-comparisons.json").read_text(encoding="utf8"))
    require(rows == previous and len(rows) == 60, "Review the new results before publishing")
    require(len({(r["team"], r["area"]) for r in rows}) == 60 and
            all(r["eligible_score"] is None for r in rows), "Incomplete or non-synthetic results")
    for script in ("report.py", "brief.py"):
        runpy.run_path(str(BASE / "runs/diagnosis" / script), run_name="__main__")
    report = (BASE / "docs/WS78_Automated_Review.md").read_text(encoding="utf8")
    note = report.split("### Supporting records")[0].rstrip() + "\n"
    note = re.sub(r"^\[One-page management brief\].*$", "[One-page management brief](Kairos_Scoring_Review.pdf)"
                  " · [All 60 comparisons](Comparisons.csv) · [Case evidence](Case_Evidence.json)", note, flags=re.M)
    note = note.replace("../runs/final-verification/case-evidence.json", "Case_Evidence.json")
    note = note.replace("[plan](../Hackathon%20Evaluation%20Engine%20Plan.pdf)", "Hackathon Evaluation Engine Plan")
    require("../" not in note, "External relative links remain")
    table = io.StringIO(newline="")
    csv_out = csv.writer(table)
    csv_out.writerow(["Blind project", "Area", "Qwen3 before", "SmolLM2 before", "Previous gap",
                      "Qwen3 after", "SmolLM2 after", "Revised gap", "Review status"])
    for r in rows:
        require(re.fullmatch(r"Team #\d{3}", r["team"]) and r["area"] in {"idea", "pitch"},
                "Invalid project or module")
        a, b = r["original"], r["current"]
        csv_out.writerow([r["team"], r["area"], a["qwen3"], a["smollm2"], r["before_gap"],
                          b["qwen3"], b["smollm2"], r["after_gap"], "Synthetic example only"])
    files = {"Kairos_Scoring_Review.pdf": (BASE / "docs/Kairos_Scoring_Review.pdf").read_bytes(),
             "Findings.md": note.encode("utf8"), "Comparisons.csv": table.getvalue().encode("utf-8-sig"),
             "Case_Evidence.json": (RESULT / "case-evidence.json").read_bytes()}
    for name, content in files.items():
        if not name.endswith(".pdf"):
            require(not re.search(r"(?i)[a-z]:[\\/]+(?:users|kairos)[\\/]", content.decode("utf-8-sig")),
                    f"Local file path found in {name}")
    target = BASE / "Kairos_Scoring_Review.zip"
    tmp = target.with_suffix(".zip.pending")
    with zipfile.ZipFile(tmp, mode="x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in files.items():
            z.writestr(name, data)
    with zipfile.ZipFile(tmp) as z:
        require(z.testzip() is None and all(z.read(n) == data for n, data in files.items()), "ZIP verification failed")
    tmp.replace(target)
    print("Verified management package", target)


if __name__ == "__main__":
    build()
