"""Opt-in Shadow v4 reader (chunking, editable buzzwords, metadata ordering, v3 diff).

Never modifies Tier 1 `evaluator.py` or `reader.py`. Outputs advisory diffs only.
"""
from __future__ import annotations

import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BUZZWORDS = json.loads((ROOT / "contracts/buzzwords.json").read_text(encoding="utf-8"))["terms"]


def load_buzzword_pattern(terms: list[str] | None = None) -> re.Pattern[str]:
    words = sorted((t.strip() for t in (terms or DEFAULT_BUZZWORDS) if t.strip()), key=len, reverse=True)
    escaped = "|".join(re.escape(w) for w in words)
    return re.compile(rf"(?<!\w)(?:{escaped})(?!\w)", re.IGNORECASE)


def find_unverified_buzzwords(
    evidence: dict[str, dict],
    claims: list[dict],
    *,
    terms: list[str] | None = None,
) -> list[dict[str, str]]:
    """Flag hype terms from `contracts/buzzwords.json` not backed by a supported claim."""
    pattern = load_buzzword_pattern(terms)
    hits: list[dict[str, str]] = []
    for key, item in sorted(evidence.items()):
        if item.get("kind") not in ("slide", "transcript", "readme"):
            continue
        text = str(item.get("text", ""))
        found = sorted({m.group(0) for m in pattern.finditer(text)})
        if not found:
            continue
        supported = [
            c.get("quote", "")
            for c in claims
            if c.get("source") == key and c.get("status") == "supported"
        ]
        missing = [t for t in found if not any(re.search(rf"(?<!\w){re.escape(t)}(?!\w)", q, re.I) for q in supported)]
        if missing:
            hits.append({"id": key, "terms": ", ".join(missing)})
    return hits


def chunk_passage(text: str, *, max_chars: int = 1200, overlap: int = 200) -> list[str]:
    """Sliding-window splitter for decks/transcripts exceeding tiny model context limits."""
    if max_chars <= overlap or max_chars <= 0:
        raise ValueError("max_chars must exceed overlap")
    clean = text.strip()
    if len(clean) <= max_chars:
        return [clean] if clean else []
    chunks: list[str] = []
    start = 0
    step = max_chars - overlap
    while start < len(clean):
        chunks.append(clean[start : start + max_chars])
        if start + max_chars >= len(clean):
            break
        start += step
    return chunks


def shadow_diff(v3_score: int | None, v4_score: int | None, buzz_hits: list[dict[str, str]]) -> dict[str, object]:
    delta = (v4_score - v3_score) if (v3_score is not None and v4_score is not None) else None
    return {
        "shadow_version": "v4-draft",
        "v3_score": v3_score,
        "v4_score": v4_score,
        "delta": delta,
        "expanded_buzzword_hits": buzz_hits,
        "event_status": "HOLD",
        "replaces_v3": False,
    }
