"""Cross-platform clean-clone verifier for the Kairos GitHub repository.

Verifies Tier 1 cryptographic locks, archived audit chains, Python syntax,
strict JSON/JSONL validity, notebook schemas, Markdown relative links (rejecting
missing or gitignored targets), and basic secret/local-path hygiene. Requires
only Python 3.13 + requirements.txt (no models/, runtime/, runs/, or files.sha256).
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "src" / "cli")]

from engine.content import digest, file_hash  # noqa: E402
from engine.scorer import verify  # noqa: E402

SECRET_RE = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}"
    r"|AKIA[0-9A-Z]{16}|hf_[A-Za-z0-9]{20,}|BEGIN (?:RSA|OPENSSH|EC|PRIVATE) KEY)"
)
LOCAL_PATH_RE = re.compile(r"(?i)(?:[a-z]:[\\/]+(?:kairos|users)[\\/]|/users/|/home/[^/\s]+/)")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def strict_pairs(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def reject_constant(val):
    raise ValueError(f"invalid JSON constant: {val}")


def load_strict(path: pathlib.Path):
    return json.loads(
        path.read_text(encoding="utf-8-sig"),
        object_pairs_hook=strict_pairs,
        parse_constant=reject_constant,
    )


def git_tracked() -> list[str]:
    out = subprocess.check_output(["git", "-C", str(ROOT), "ls-files"], text=True)
    return [line.strip() for line in out.splitlines() if line.strip()]


def is_gitignored(rel_posix: str) -> bool:
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "check-ignore", "-q", "--no-index", rel_posix],
        capture_output=True,
    )
    return proc.returncode == 0


def check_tier1_locks(errors: list[str], stats: dict[str, int]) -> None:
    pilot_lock = load_strict(ROOT / "archive/reports/pilot.lock.json")
    for name, expected in sorted(pilot_lock["source"].items()):
        actual = file_hash(ROOT / "src/engine" / name)
        if actual != expected:
            errors.append(f"Tier 1 mismatch (src/engine/{name}): {actual} != {expected}")
        stats["tier1_hashes"] += 1
    for name, expected in sorted(pilot_lock["input_files"].items()):
        actual = file_hash(ROOT / "data/pilot_fixture" / name)
        if actual != expected:
            errors.append(f"Tier 1 mismatch (data/pilot_fixture/{name}): {actual} != {expected}")
        stats["tier1_hashes"] += 1

    pilot_summary = load_strict(ROOT / "archive/reports/summary.json")
    if digest(pilot_lock) != pilot_summary["freeze"]:
        errors.append("archive/reports/summary.json freeze mismatch")
    pilot_rows = verify(ROOT / "archive/reports/audit.jsonl", pilot_summary["freeze"], pilot_summary["head"])
    for name, expected in pilot_rows[-1].get("outputs", {}).items():
        actual = file_hash(ROOT / "archive/reports" / name)
        if actual != expected:
            errors.append(f"archive/reports/{name} digest mismatch")
        stats["archive_outputs"] += 1
    stats["audit_chains"] += 1

    q_lock = load_strict(ROOT / "archive/quality/quality.lock.json")
    if q_lock["source"] != pilot_lock["source"]:
        errors.append("quality.lock.json source hashes differ from pilot.lock.json")
    runner_actual = file_hash(ROOT / "src/cli/validate_cohort.py")
    if runner_actual != q_lock["runner"]:
        errors.append(f"Tier 1 mismatch (src/cli/validate_cohort.py): {runner_actual} != {q_lock['runner']}")
    stats["tier1_hashes"] += 1
    q_report = load_strict(ROOT / "archive/quality/quality.json")
    if digest(q_lock) != q_report["freeze"]:
        errors.append("archive/quality/quality.json freeze mismatch")
    q_rows = verify(ROOT / "archive/quality/quality.jsonl", q_report["freeze"], q_report["head"])
    if digest(q_report["metrics"]) != q_rows[-1]["metrics"]:
        errors.append("archive/quality/quality.json metrics digest mismatch")
    stats["audit_chains"] += 1

    orig_lock = load_strict(ROOT / "archive/diagnostics/original.lock.json")
    orig_summary = load_strict(ROOT / "archive/diagnostics/original-summary.json")
    if digest(orig_lock) != orig_summary["freeze"]:
        errors.append("archive/diagnostics/original-summary.json freeze mismatch")
    verify(ROOT / "archive/diagnostics/original-audit.jsonl", orig_summary["freeze"], orig_summary["head"])
    stats["audit_chains"] += 1


def check_files(tracked: list[str], errors: list[str], stats: dict[str, int]) -> None:
    import nbformat

    for rel in tracked:
        p = ROOT / rel
        if not p.is_file():
            errors.append(f"Tracked file missing on disk: {rel}")
            continue
        if p.suffix == ".py":
            try:
                compile(p.read_bytes(), str(p), "exec")
                stats["python_compiled"] += 1
            except SyntaxError as exc:
                errors.append(f"SyntaxError in {rel}: {exc}")
        elif p.suffix == ".json":
            try:
                load_strict(p)
                stats["json_valid"] += 1
            except Exception as exc:
                errors.append(f"Invalid JSON in {rel}: {exc}")
        elif p.suffix == ".jsonl":
            try:
                for idx, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                    if line.strip():
                        json.loads(line, object_pairs_hook=strict_pairs, parse_constant=reject_constant)
                stats["jsonl_valid"] += 1
            except Exception as exc:
                errors.append(f"Invalid JSONL in {rel}:{idx}: {exc}")
        elif p.suffix == ".ipynb":
            try:
                nb = nbformat.read(p, as_version=4)
                nbformat.validate(nb)
                for cell in nb.cells:
                    if cell.cell_type == "code":
                        compile(cell.source, str(p), "exec")
                stats["notebooks_valid"] += 1
            except Exception as exc:
                errors.append(f"Invalid notebook {rel}: {exc}")
        elif p.suffix.lower() == ".md":
            text = p.read_text(encoding="utf-8")
            stats["markdown_files"] += 1
            # Validate internal relative links (ignore anchors, web URLs, mailto, and code fences).
            stripped = re.sub(r"```.*?```", "", text, flags=re.S)
            for match in LINK_RE.finditer(stripped):
                raw_target = match.group(1).strip()
                parts = urlsplit(raw_target)
                if parts.scheme in ("http", "https", "mailto") or not parts.path:
                    continue
                target_path = (p.parent / unquote(parts.path)).resolve()
                try:
                    target_rel = target_path.relative_to(ROOT).as_posix()
                except ValueError:
                    errors.append(f"Markdown link escapes repo root: {rel} -> {raw_target}")
                    continue
                if not target_path.exists():
                    errors.append(f"Broken Markdown link: {rel} -> {raw_target}")
                elif is_gitignored(target_rel):
                    errors.append(f"Markdown links to gitignored path: {rel} -> {raw_target}")
                stats["markdown_links"] += 1
            if LOCAL_PATH_RE.search(stripped):
                errors.append(f"Machine-specific local path found in {rel}")

        if p.suffix.lower() not in {".pdf", ".wav", ".zip", ".png", ".onnx", ".gguf", ".bin"}:
            content = p.read_text(encoding="utf-8", errors="replace")
            if SECRET_RE.search(content):
                errors.append(f"Potential secret pattern detected in {rel}")
            if rel != "tools/check_repo.py" and p.suffix.lower() in {".py", ".yml", ".yaml", ".toml", ".json", ".ps1"}:
                if LOCAL_PATH_RE.search(content):
                    errors.append(f"Machine-specific local path found in {rel}")


def main() -> int:
    errors: list[str] = []
    stats = {
        "tier1_hashes": 0,
        "archive_outputs": 0,
        "audit_chains": 0,
        "python_compiled": 0,
        "json_valid": 0,
        "jsonl_valid": 0,
        "notebooks_valid": 0,
        "markdown_files": 0,
        "markdown_links": 0,
    }
    tracked = git_tracked()
    try:
        check_tier1_locks(errors, stats)
    except Exception as exc:
        errors.append(f"Tier 1 check error: {type(exc).__name__}: {exc}")
    check_files(tracked, errors, stats)

    result = {"tracked_files": len(tracked), "checks": stats, "errors": errors}
    print(json.dumps(result, indent=2))
    if errors:
        return 1
    print("Clean-clone repository verification passed. Event status: HOLD.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
