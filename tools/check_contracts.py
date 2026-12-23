"""Verify shared `contracts/` stay byte-aligned with Tier 1/2 Python and Rust."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src")]

from engine.reader import EXAMPLES, ROLES  # noqa: E402
from ws78.evidence_roles import CONTRAST  # noqa: E402


def main() -> int:
    errors: list[str] = []
    prompts_path = ROOT / "contracts/prompts.json"
    prompts = json.loads(prompts_path.read_text(encoding="utf-8"))
    if prompts["roles"] != list(ROLES):
        errors.append(f"contracts/prompts.json roles mismatch: {prompts['roles']} != {list(ROLES)}")
    if prompts["examples"] != EXAMPLES:
        errors.append("contracts/prompts.json examples differ from src/engine/reader.py EXAMPLES")
    if prompts["contrast"] != CONTRAST:
        errors.append("contracts/prompts.json contrast differs from src/ws78/evidence_roles.py CONTRAST")

    # Confirm Python LLM module and Rust server both point to contracts/prompts.json.
    llm_rs = (ROOT / "src/bin/server/llm.rs").read_text(encoding="utf-8")
    if 'include_str!("../../../contracts/prompts.json")' not in llm_rs:
        errors.append("src/bin/server/llm.rs must embed contracts/prompts.json")
    prov_py = (ROOT / "src/llm/providers.py").read_text(encoding="utf-8")
    if "contracts/prompts.json" not in prov_py:
        errors.append("src/llm/providers.py must load contracts/prompts.json")

    for name in ("buzzwords.json", "module-output.schema.json"):
        p = ROOT / "contracts" / name
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON in contracts/{name}: {exc}")

    print(json.dumps({"contracts_checked": 3, "errors": errors}, indent=2))
    if errors:
        return 1
    print("Contract parity check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
