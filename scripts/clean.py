"""Safely clean ONLY regenerable local build caches (dry-run by default)."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SAFE_TARGETS = (
    "target/debug",
    "target/release",
    "web/test-results",
    "web/playwright-report",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
)
PROTECTED = ("models", "runtime", "runs", "archive", "data", "files.sha256", ".venv", ".git")


def _dir_size(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Actually delete listed caches (default is dry-run)")
    parser.add_argument("--include-dist", action="store_true", help="Also remove web/dist")
    args = parser.parse_args()
    targets = list(SAFE_TARGETS) + (["web/dist"] if args.include_dist else [])
    total = 0
    for rel in targets:
        top = rel.split("/")[0]
        if top in PROTECTED:
            raise RuntimeError(f"Refusing to touch protected path: {rel}")
        p = ROOT / rel
        if not p.exists():
            continue
        size = _dir_size(p)
        total += size
        print(f"{'DELETE' if args.apply else 'DRY-RUN'}  {size / (1024 * 1024):8.2f} MB  {rel}")
        if args.apply:
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
    print(f"Total {'reclaimed' if args.apply else 'reclaimable'}: {total / (1024 * 1024):.2f} MB (protected paths untouched)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
