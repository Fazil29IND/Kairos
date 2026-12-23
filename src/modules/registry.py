"""Validate & merge external module outputs (codebase, architecture, security, performance, design)."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
EXTERNAL_MODULES = ("codebase", "architecture", "security", "performance", "design")
ALL_MODULES = (*EXTERNAL_MODULES, "idea", "pitch")
_SCHEMA = json.loads((ROOT / "contracts/module-output.schema.json").read_text(encoding="utf-8"))
_VALIDATOR = Draft202012Validator(_SCHEMA)


def validate_module_payload(payload: dict) -> list[str]:
    """Validate an external module JSON payload against `contracts/module-output.schema.json`."""
    errors = [e.message for e in sorted(_VALIDATOR.iter_errors(payload), key=lambda e: list(e.path))]
    if not errors:
        teams = [row["team"] for row in payload["scores"]]
        if len(teams) != len(set(teams)):
            errors.append("Duplicate team entry in module payload")
    return errors


def import_manual_csv(module: str, csv_text: str, *, producer: str = "manual-specialist") -> dict:
    """Convert a specialist CSV (`team,score,citations,justification,flags`) into module JSON."""
    if module not in EXTERNAL_MODULES:
        raise ValueError(f"Unsupported external module '{module}'")
    rows: list[dict] = []
    reader = csv.DictReader(io.StringIO(csv_text))
    for rec in reader:
        raw_score = (rec.get("score") or "").strip()
        score: float | None = None if raw_score == "" else float(raw_score)
        cites = [c.strip() for c in (rec.get("citations") or "").split(";") if c.strip()]
        flags = [f.strip() for f in (rec.get("flags") or "").split(";") if f.strip()]
        rows.append(
            {
                "team": rec["team"].strip(),
                "score": score,
                "citations": cites,
                "justification": (rec.get("justification") or "").strip(),
                "flags": flags,
            }
        )
    payload = {
        "module": module,
        "schema_version": "kairos-module-v1",
        "producer": producer,
        "event_status": "HOLD",
        "audit_hash": None,
        "scores": rows,
    }
    errs = validate_module_payload(payload)
    if errs:
        raise ValueError("; ".join(errs))
    return payload


def assemble_matrix(module_payloads: list[dict]) -> dict[str, object]:
    """Merge module payloads into a 7-area matrix with ZERO imputation (missing -> HOLD)."""
    by_mod: dict[str, dict[str, float | None]] = {}
    for payload in module_payloads:
        errs = validate_module_payload(payload)
        if errs:
            raise ValueError(f"Invalid payload for {payload.get('module')}: {'; '.join(errs)}")
        mod = payload["module"]
        if mod in by_mod:
            raise ValueError(f"Duplicate payload for module '{mod}'")
        by_mod[mod] = {row["team"]: row["score"] for row in payload["scores"]}
    teams = sorted({t for m in by_mod.values() for t in m})
    missing: list[str] = []
    matrix: dict[str, dict[str, float | None]] = {}
    for team in teams:
        row: dict[str, float | None] = {}
        for mod in ALL_MODULES:
            val = by_mod.get(mod, {}).get(team)
            row[mod] = val
            if val is None:
                missing.append(f"{team}:{mod}")
        matrix[team] = row
    return {
        "event_status": "HOLD",
        "complete": not missing,
        "missing": missing,
        "matrix": matrix,
    }
