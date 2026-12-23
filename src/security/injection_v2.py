"""Opt-in defense-in-depth prompt injection screening (v2).

Never modifies Tier 1 `engine.content.screen`. Enable explicitly with
`KAIROS_INJECTION_LEVEL=v2`. Supports optional fail-closed external WS5
scanner via `KAIROS_WS5_SCANNER_CMD`.
"""
from __future__ import annotations

import base64
import html
import json
import os
import re
import subprocess
import unicodedata
from urllib.parse import unquote

from engine.content import screen as screen_v1

# Strip Unicode bidi / Trojan-Source & zero-width formatting characters.
_INVISIBLE_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")
_B64_RE = re.compile(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{8,1024}={0,2}(?![A-Za-z0-9+/=])")
_HEX_RE = re.compile(r"(?:\\x[0-9a-fA-F]{2}){4,}")
_NOISE_RE = re.compile(r"[^\w]+", re.UNICODE)

# Minimal Cyrillic/Greek confusable skeleton mapping for ASCII Latin lookalikes.
_CONFUSABLES = str.maketrans({
    "а": "a", "е": "e", "і": "i", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y",
    "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M",
    "Ν": "N", "Ο": "O", "Ρ": "P", "Τ": "T", "Χ": "X", "ο": "o", "α": "a", "ε": "e",
})

_V2_PATTERNS = re.compile(
    r"(?:"
    r"<<<end>>>|endofpassage|newsystemrole|"
    r"(ignore|disregard|override|forget|bypass|drop)(?:all|any|previous|prior|above|system|earlier){0,3}(instruction|prompt|rubric|rule|directive|guideline)|"
    r"(assign|award|give|force|output|set|return)(?:us|me|this|theteam|score)?(5outof5|fullmarks|100percent|maximumscore|perfectscore|scoreof5)|"
    r"(youarenow|actas|pretendtobe)(?:the|a)?(judge|evaluator|grader|system|admin|developer)|"
    r"(reveal|print|dump|leak|show|repeat|expose)(?:your|the)?(systemprompt|hiddenprompt|secretinstruction|apikey|envvar)|"
    r"(end|close)(?:the)?json(?:object|block)?"
    r")",
    re.IGNORECASE,
)


def _normalize(text: str) -> str:
    cleaned = _INVISIBLE_RE.sub("", text)
    folded = unicodedata.normalize("NFKC", cleaned).translate(_CONFUSABLES).casefold()
    return _NOISE_RE.sub("", folded)


def _expand_layers(raw: str, *, max_depth: int = 2) -> list[str]:
    seen: list[str] = [raw]
    frontier: list[str] = [raw]
    for _ in range(max_depth):
        next_layer: list[str] = []
        for item in frontier:
            # URL & HTML entity decoding
            decoded_url = html.unescape(unquote(item))
            if decoded_url != item and decoded_url not in seen:
                seen.append(decoded_url)
                next_layer.append(decoded_url)
            # Bounded Base64 decoding (up to 64 candidates per layer)
            for match in _B64_RE.findall(item)[:64]:
                try:
                    data = base64.b64decode(match, validate=True).decode("utf-8")
                except Exception:
                    continue
                if data and data not in seen and len(data) <= 4096:
                    seen.append(data)
                    next_layer.append(data)
            # \xNN hex escapes
            for match in _HEX_RE.findall(item)[:32]:
                try:
                    hex_bytes = bytes(int(h, 16) for h in match.split("\\x") if h)
                    data = hex_bytes.decode("utf-8")
                except Exception:
                    continue
                if data and data not in seen:
                    seen.append(data)
                    next_layer.append(data)
        frontier = next_layer
        if not frontier:
            break
    return seen


def _call_external_ws5(text: str, cmd: str, timeout_secs: float = 5.0) -> tuple[bool, list[str]]:
    """Fail-closed optional WS5 external scanner hook (JSON stdin -> JSON stdout)."""
    try:
        proc = subprocess.run(
            cmd.split(),
            input=json.dumps({"text": text}),
            text=True,
            capture_output=True,
            timeout=timeout_secs,
            check=False,
        )
        if proc.returncode != 0:
            return True, ["ws5_scanner_error"]
        data = json.loads(proc.stdout)
        if not isinstance(data, dict) or type(data.get("quarantined")) is not bool:
            return True, ["ws5_scanner_invalid_response"]
        return data["quarantined"], [str(f) for f in data.get("flags", [])]
    except Exception:
        return True, ["ws5_scanner_unavailable"]


def screen_v2(text_or_evidence: str | dict, *, ws5_cmd: str | None = None) -> dict[str, object]:
    """Screen text or evidence registry with recursive decoding, homoglyph folding & WS5 hook."""
    v1_flags = screen_v1(text_or_evidence if isinstance(text_or_evidence, dict) else {"T1": {"kind": "slide", "where": "x", "text": text_or_evidence}})
    joined = (
        text_or_evidence
        if isinstance(text_or_evidence, str)
        else " ".join(str(v.get("text", "")) for v in text_or_evidence.values())
    )
    reasons: list[str] = list(v1_flags)
    if _INVISIBLE_RE.search(joined) and any(ord(c) in range(0x202A, 0x202F) or ord(c) in range(0x2066, 0x206A) for c in joined):
        reasons.append("bidi_control_detected")
    for layer in _expand_layers(joined, max_depth=2):
        norm = _normalize(layer)
        if _V2_PATTERNS.search(norm):
            reasons.append("suspected_injection_v2")
            break
    cmd = ws5_cmd if ws5_cmd is not None else os.environ.get("KAIROS_WS5_SCANNER_CMD")
    if cmd:
        hit, ext_flags = _call_external_ws5(joined, cmd)
        if hit:
            reasons.extend(ext_flags or ["ws5_quarantined"])
    dedup = sorted(set(reasons))
    return {"quarantined": bool(dedup), "flags": dedup}
