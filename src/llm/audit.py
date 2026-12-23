"""Dedicated manifest builder for API/hybrid runs (never overwrites archive/ or scorer.manifest)."""
from __future__ import annotations

from pathlib import Path
import platform

from engine.content import file_hash
from engine.reader import EXAMPLES, TASK
from engine.rubric import RUBRIC, instructions

from .providers import SYSTEM_PROMPT


def llm_manifest(
    *,
    mode: str,
    models: list[dict[str, object]],
    runs_per_model: int,
    input_path: Path | None,
    policy: dict[str, object],
) -> dict[str, object]:
    """Build a dedicated Tier 3 lock manifest without assuming qwen3/smollm2 templates."""
    api_parity = all(bool(m.get("api_parity")) for m in models) and len(models) == 2
    src_dir = Path(__file__).parent
    return {
        "schema_version": "kairos-llm-v1",
        "event_status": "HOLD",
        "mode": mode,
        "api_parity": api_parity,
        "runs_per_model": runs_per_model,
        "python": platform.python_version(),
        "models": models,
        "system_prompt": SYSTEM_PROMPT,
        "prompts": {a: instructions(a) for a in ("idea", "pitch")},
        "role_examples": EXAMPLES,
        "role_task": TASK,
        "rubric": RUBRIC,
        "policy": policy,
        "input_sha256": file_hash(input_path) if input_path and input_path.is_file() else None,
        "source": {p.name: file_hash(p) for p in sorted(src_dir.glob("*.py"))},
    }
