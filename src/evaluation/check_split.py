"""Data-leakage guard blocking held-out evaluation overlap with tuning sets."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
_WS = re.compile(r"\s+")


def fingerprint_text(text: str) -> str:
    norm = _WS.sub(" ", text.strip().casefold())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def collect_archive_fingerprints(root: Path = ROOT) -> set[str]:
    fps: set[str] = set()
    for rel in ("archive/reports/evidence.json", "archive/diagnostics/probe-run.json"):
        p = root / rel
        if p.is_file():
            fps.add(fingerprint_text(p.read_text(encoding="utf-8")))
    q_jsonl = root / "archive/quality/quality.jsonl"
    if q_jsonl.is_file():
        for line in q_jsonl.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            ev = rec.get("request", {}).get("evidence", {})
            if isinstance(ev, dict) and ev:
                joined = " ".join(str(v.get("text", "")) for _, v in sorted(ev.items()))
                fps.add(fingerprint_text(joined))
    return fps


def check_holdout_split(
    tuning_items: dict[str, str],
    holdout_items: dict[str, str],
    *,
    archive_fps: set[str] | None = None,
) -> dict[str, object]:
    """Verify zero normalized text overlap between tuning, archive, and holdout sets."""
    tune_fp = {fingerprint_text(v): k for k, v in tuning_items.items()}
    known = set(tune_fp.keys()) | (archive_fps or set())
    overlaps: list[dict[str, str]] = []
    for team, text in sorted(holdout_items.items()):
        fp = fingerprint_text(text)
        if fp in known:
            overlaps.append({"holdout_id": team, "matched": tune_fp.get(fp, "archive")})
    return {
        "clean": not overlaps,
        "tuning_count": len(tuning_items),
        "holdout_count": len(holdout_items),
        "overlaps": overlaps,
    }
