"""Cut a new versioned SHA-256 snapshot manifest without touching v0.1.0-pilot-baseline."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PROTECTED_PREFIXES = ("runs/final-verification", "archive")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(2**20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_snapshot(label: str, targets: list[str]) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9._-]+", label):
        raise ValueError("Use only letters, digits, '.', '_' or '-' for snapshot label")
    if label.startswith("v0.1.0"):
        raise ValueError("Cannot overwrite historical v0.1.0 baseline label")
    out_dir = ROOT / "snapshots"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"{label}-checksums.json"
    if out.exists():
        raise FileExistsError(f"Snapshot already exists: {out.relative_to(ROOT)}")
    digests: dict[str, str] = {}
    for rel in targets:
        target = (ROOT / rel).resolve()
        if not target.is_relative_to(ROOT) or not target.exists():
            continue
        files = [target] if target.is_file() else sorted(p for p in target.rglob("*") if p.is_file())
        for f in files:
            key = f.relative_to(ROOT).as_posix()
            if "__pycache__" in key or key.endswith(".pyc"):
                continue
            digests[key] = sha256_file(f)
    payload = {
        "label": label,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "event_status": "HOLD",
        "files": digests,
    }
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label", help="Snapshot label (e.g. v0.2.0-rc1)")
    parser.add_argument(
        "--paths",
        nargs="+",
        default=["src/llm", "src/security", "src/evaluation", "src/modules", "contracts"],
    )
    args = parser.parse_args()
    out = build_snapshot(args.label, args.paths)
    print(f"Created {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
