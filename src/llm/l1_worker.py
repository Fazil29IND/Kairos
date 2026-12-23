"""Opt-in persistent warm L1 GGUF worker (JSONL over stdin/stdout).

Loads Qwen3-0.6B and SmolLM2-360M ONCE, keeping KV prefix caches warm across
sequential requests to eliminate ~1 GB cold reloads per request.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from engine.content import compare, screen  # noqa: E402
from engine.evaluator import request  # noqa: E402
from engine.pilot import provisioned  # noqa: E402
from ws78.evidence_roles import EvidenceRoles  # noqa: E402


def handle_payload(backend: EvidenceRoles, payload: dict) -> dict:
    area = payload["area"]
    evidence = payload["evidence"]
    if screen(evidence):
        return {"ok": False, "quarantined": True, "error": "Input quarantined by pre-inference screen"}
    claims = compare(payload["claims"], evidence)
    req = request(area, evidence, claims, payload.get("verified"))
    models: dict[str, dict[str, dict[str, float]]] = {}
    for name in ("qwen3", "smollm2"):
        raw, _usage = backend(name, 1, req)
        models[name] = json.loads(raw)["readings"]
    return {"ok": True, "models": models}


def main() -> int:
    models_dir = os.environ.get("WS_MODELS")
    if not models_dir:
        sys.stderr.write("WS_MODELS must point to a verified local model directory\n")
        return 2
    paths = provisioned(Path(models_dir))
    backend = EvidenceRoles(paths)
    sys.stdout.write(json.dumps({"ready": True, "models": ["qwen3", "smollm2"]}) + "\n")
    sys.stdout.flush()
    try:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            req_id = None
            try:
                payload = json.loads(line)
                req_id = payload.get("id")
                result = handle_payload(backend, payload)
                result["id"] = req_id
            except Exception as exc:
                result = {"id": req_id, "ok": False, "error": f"{type(exc).__name__}: {exc}"}
            sys.stdout.write(json.dumps(result) + "\n")
            sys.stdout.flush()
    finally:
        backend.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
