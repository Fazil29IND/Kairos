"""Export a detached, tamper-evident audit chain-head anchor receipt."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from engine.content import digest  # noqa: E402
from engine.scorer import verify  # noqa: E402


def build_anchor(run_dir: Path, *, hmac_key: str | None = None) -> dict[str, object]:
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    lock_file = next(run_dir.glob("*.lock.json"), None)
    if not lock_file:
        raise FileNotFoundError(f"No *.lock.json found in {run_dir}")
    lock_obj = json.loads(lock_file.read_text(encoding="utf-8"))
    if digest(lock_obj) != summary["freeze"]:
        raise ValueError("Lock digest does not match summary.json freeze")
    rows = verify(run_dir / "audit.jsonl", summary["freeze"], summary["head"])
    receipt: dict[str, object] = {
        "schema_version": "kairos-anchor-v1",
        "anchored_utc": datetime.now(timezone.utc).isoformat(),
        "run_name": run_dir.name,
        "freeze": summary["freeze"],
        "head": summary["head"],
        "verified_records": len(rows),
        "event_status": "HOLD",
    }
    raw = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = hashlib.sha256(raw).hexdigest()
    if hmac_key:
        receipt["hmac_sha256"] = hmac.new(hmac_key.encode("utf-8"), raw, hashlib.sha256).hexdigest()
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="Run directory containing summary.json, audit.jsonl, and *.lock.json")
    parser.add_argument("--output", type=Path, required=True, help="External destination path for detached anchor JSON")
    args = parser.parse_args()
    receipt = build_anchor(args.run_dir, hmac_key=os.environ.get("KAIROS_ANCHOR_KEY"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote anchor receipt: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
