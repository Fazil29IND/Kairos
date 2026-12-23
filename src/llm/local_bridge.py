"""Dedicated stdin/stdout bridge for L1 pinned GGUF models (EvidenceRoles)."""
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


def main() -> int:
    models_dir = os.environ.get("WS_MODELS")
    if not models_dir:
        sys.stderr.write("WS_MODELS must point to a verified local model directory\n")
        return 2
    payload = json.loads(sys.stdin.read())
    area = payload["area"]
    evidence = payload["evidence"]
    if screen(evidence):
        sys.stderr.write("Input quarantined by pre-inference injection screen\n")
        return 3
    claims = compare(payload["claims"], evidence)
    req = request(area, evidence, claims, payload.get("verified"))
    paths = provisioned(Path(models_dir))
    backend = EvidenceRoles(paths)
    try:
        out_models: dict[str, dict[str, dict[str, float]]] = {}
        for name in ("qwen3", "smollm2"):
            raw, _usage = backend(name, 1, req)
            parsed = json.loads(raw)
            out_models[name] = parsed["readings"]
    finally:
        backend.close()
    sys.stdout.write(json.dumps({"models": out_models}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
