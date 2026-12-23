"""Verify or sync web/public/demo/* assets from their canonical repo sources."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
PAIRS = (
    ("data/pilot_fixture/deck.pdf", "web/public/demo/deck.pdf"),
    ("data/pilot_fixture/pitch.wav", "web/public/demo/pitch.wav"),
    ("docs/Kairos_Scoring_Review.pdf", "web/public/demo/Kairos_Scoring_Review.pdf"),
)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync", action="store_true", help="Copy canonical files into web/public/demo/")
    args = parser.parse_args()
    mismatches = 0
    for src_rel, dst_rel in PAIRS:
        src, dst = ROOT / src_rel, ROOT / dst_rel
        if not src.is_file():
            sys.stderr.write(f"Missing canonical source: {src_rel}\n")
            return 1
        if args.sync:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            print(f"Synced {dst_rel}")
        elif not dst.is_file() or _digest(src) != _digest(dst):
            sys.stderr.write(f"Mismatch: {src_rel} != {dst_rel}\n")
            mismatches += 1
        else:
            print(f"OK {dst_rel}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    raise SystemExit(main())
