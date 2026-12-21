"""Verify archived pilot integrity, current workspace hashes, and local models.

Does not infer organizer approval, gold calibration, or event readiness from test results.
"""
from pathlib import Path
from engine.content import file_hash
from engine.pilot import load, provisioned, Replay
from validate_cohort import check_outputs


def check(root):
    root = Path(root)
    reports = root / "archive/reports"
    quality = root / "archive/quality"
    fixture = root / "data/pilot_fixture"
    engine_dir = root / "src/engine"
    legacy_runner = root / "src/cli/validate_cohort.py"

    summary = load(reports / "summary.json")
    lock = load(reports / "pilot.lock.json")
    audit = Replay(reports)
    outputs = audit.rows[-1]["outputs"]
    for name, expected in outputs.items():
        if file_hash(reports / name) != expected:
            raise ValueError("Archived report changed: " + name)
    for name, expected in lock["input_files"].items():
        if file_hash(fixture / name) != expected:
            raise ValueError("Archived pilot fixture changed: " + name)
    ids = {p.name: file_hash(p) for p in engine_dir.glob("*.py")}
    if ids != lock["source"]:
        raise ValueError("Frozen pilot engine changed after recorded pilot")
    metrics = check_outputs(quality)
    qlock = load(quality / "quality.lock.json")
    if qlock["source"] != ids or qlock["runner"] != file_hash(legacy_runner):
        raise ValueError("Archived cohort run did not use this engine/runner")
    if (root / "models").is_dir():
        provisioned(root / "models")
        print("Local model digests verified.")
    else:
        print("Replay only. No local models directory. Live inference is unavailable.")
    manifest = root / "files.sha256"
    lines = manifest.read_text(encoding="utf-8").splitlines() if manifest.is_file() else []
    if not any(row.strip() for row in lines):
        raise ValueError("Missing or empty workspace manifest")
    checked = set()
    for line in lines:
        if not line.strip():
            continue
        h, name = line.split("  ", 1)
        if name in checked or not (root / name).resolve().is_relative_to(root.resolve()):
            raise ValueError("Duplicate or external manifest entry: " + name)
        checked.add(name)
        if file_hash(root / name) != h:
            raise ValueError("File digest differs: " + name)
    print("Workspace manifest verified.", len(checked), "files.")
    print("Archive verified.", summary["accepted"], "pilot runs and", metrics["scored"], "module results.")
    latest = root / "runs/final-verification"
    if (latest / "checksums.json").is_file():
        checks = load(latest / "checksums.json")
        for group, folder in (("inputs", latest / "inputs"), ("artifacts", latest), ("implementation", root)):
            if not checks[group]:
                raise ValueError("Empty verification section: " + group)
            for name, expected in checks[group].items():
                p = (folder / name).resolve()
                if not p.is_relative_to(folder.resolve()) or file_hash(p) != expected:
                    raise ValueError("Final verification file changed: " + name)
        report = load(latest / "report.json")
        cohort = report["cohort"]
        print("Latest recorded synthetic review.", report["checks"]["tests"], "tests passed.",
              cohort["after_unequal"], "unequal medians in", cohort["comparisons"], "comparisons.")
    else:
        print("Final verification evidence is unavailable in this copy.")
    print("Event status: HOLD. Judge calibration is pending. No event ranking.")
    return summary


if __name__ == "__main__":
    check(Path(__file__).resolve().parents[2])
