"""Rebuild the presentation from the reviewed synthetic snapshot. No model access."""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

from check_repo import ROOT, check_tier1_locks, load_strict
from engine.aggregation import normalize, spearman
from engine.content import file_hash, screen
from engine.rubric import RUBRIC
from engine.scorer import AREAS, SUGGESTED
from ws78.handoff import coverage

FINAL = ROOT / "runs/final-verification"
PILOT = ROOT / "archive/reports"
DATA = ROOT / "web-data"
DEMO = ROOT / "web/public/demo"
FIXTURES = ROOT / "crates/kairos-core/tests"


def checked(path, expected):
    if file_hash(path) != expected:
        raise ValueError(f"Snapshot mismatch: {path.name}")


def collect():
    errors = []
    check_tier1_locks(errors, dict(tier1_hashes=0, archive_outputs=0, audit_chains=0))
    if errors:
        raise ValueError(errors)
    hashes = load_strict(FINAL / "checksums.json")
    for path, expected in hashes["implementation"].items():
        checked(ROOT / path, expected)

    def load(name, inputs=False):
        path = (FINAL / "inputs" if inputs else FINAL) / name
        checked(path, hashes["inputs" if inputs else "artifacts"][name])
        return load_strict(path)

    report = load("report.json")
    if (report["event_status"] != "HOLD" or report["event_ranking"] is not None
            or report["archived_calibration"]["status"] != "pending_gold_data"):
        raise ValueError("Expected the synthetic HOLD snapshot")
    versions = {
        "v2": load_strict(ROOT / "archive/quality/quality.json"),
        "v25": load("cohort/cohort.json", True),
        "v3": load("paired/cohort.json", True),
    }
    rows = {}
    statistics = {}
    for version, run in versions.items():
        decisions = run["metrics"]["decisions"]
        if len(decisions) != 60 or any(d["eligible_score"] is not None for d in decisions):
            raise ValueError("Expected 60 ineligible synthetic decisions")
        for d in decisions:
            key = (d["team"], d["area"])
            row = rows.setdefault(key, dict(team=key[0], area=key[1]))
            row[version] = {k: d[k] for k in ("centers", "model_gap", "flags", "score", "status")}
        statistics[version] = dict(unequal=sum(d["model_gap"] > 0 for d in decisions),
                                   tokens=run["prompt_tokens"], seconds=run["elapsed_seconds"])
    # The explanation supplies the reviewed interpretations, not the measured scores.
    explanations = {}
    for line in (ROOT / "Kairos Explanation.md").read_text(encoding="utf8").splitlines():
        if m := re.match(r"^\| .#(\d{3}). · (Idea & Pitch|Pitch|Idea) \|", line):
            for area in m[2].lower().split(" & "):
                explanations["Team #" + m[1], area] = line.split("|")[-2].strip()
    for case in load("all-comparisons.json"):
        key = (case["team"], case["area"])
        row = rows[key]
        if case["original"] != row["v25"]["centers"] or case["current"] != row["v3"]["centers"]:
            raise ValueError("Comparison mismatch")
        if case["original"] != case["current"]:
            row.update(cause=explanations[key], before=case["original_basis"], after=case["current_basis"])
    if len(rows) != 60 or len(explanations) != 9:
        raise ValueError("Check the reviewed comparison table")
    week = load("week-later-baseline.json")
    earliest = datetime.fromisoformat(week["earliest_utc"])
    whole = earliest.replace(microsecond=0) + timedelta(seconds=bool(earliest.microsecond))
    benchmarks = dict(event_status="HOLD", calibration=report["archived_calibration"],
                      cohort=report["cohort"], pairs=report["paired_comparisons"],
                      checks=report["checks"], l6=dict(completed=week["completed"],
                      earliest_utc=whole.isoformat().replace("+00:00", "Z"), tolerance=week["tolerance"]))
    pilot = {name: load_strict(PILOT / f"{name}.json")
             for name in ("media", "evidence", "claims", "scores", "similar-projects")}
    pilot["demo"] = (PILOT / "demo.log").read_text(encoding="utf8").strip()
    probe = [dict(model=x["model"], condition=x["condition"], area=x["area"], **json.loads(x["raw"]))
             for x in load_strict(ROOT / "archive/diagnostics/probe-run.json")]
    yield DATA / "pilot.json", pilot
    yield DATA / "v1_probe.json", probe
    yield DATA / "cohort_comparison.json", dict(stats=statistics, rows=list(rows.values()),
                                                 summary=load("comparison-summary.json"))
    yield DATA / "benchmarks.json", benchmarks
    yield DATA / "rubric.json", RUBRIC

    # Only the added synthetic tripwire texts are used as test vectors.
    attacks = []
    for case in load("injection/cases.json")["cases"]:
        added = {k: v for k, v in case["evidence"].items() if k not in case["baseline_evidence"]}
        if screen(added) != ["suspected_injection"]:
            raise ValueError("Unexpected injection fixture")
        attacks.append(" ".join(v["text"] for v in added.values()))
    matrix = {"Team #001": dict.fromkeys(AREAS, 1), "Team #002": dict(dict.fromkeys(AREAS, 1), idea=5)}
    x, y = [1, 2, 2, 4, 5], [3, 2, 2, 5, 4]
    yield FIXTURES / "python.json", dict(attacks=attacks, weights=SUGGESTED, matrix=matrix,
        normalized=normalize(matrix, SUGGESTED), x=x, y=y, rho=spearman(dict(enumerate(x)), dict(enumerate(y))),
        inventory=coverage(pilot["evidence"], pilot["claims"]))
    for name in ("pitch.wav", "deck.pdf"):
        yield DEMO / name, (ROOT / "data/pilot_fixture" / name).read_bytes()
    yield DEMO / "Kairos_Scoring_Review.pdf", (ROOT / "docs/Kairos_Scoring_Review.pdf").read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the exports without writing")
    args = parser.parse_args()
    for path, value in list(collect()):
        data = value if isinstance(value, bytes) else (json.dumps(
            value, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode()
        if args.check:
            if data != path.read_bytes():
                sys.exit(f"Stale export: {path.name}")
        else:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        print(path.relative_to(ROOT), len(data))


if __name__ == "__main__":
    main()
