"""CLI for dual-LLM status checks and advisory scoring (outputs to runs/llm-*)."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from llm.config import load_config  # noqa: E402
from llm.role_reader import EmbeddingRoleReader, StructuredRoleReader  # noqa: E402
from llm.runner import run_bundle  # noqa: E402


def _make_reader(cfg, provider, method: str):
    return EmbeddingRoleReader(cfg, provider) if method == "embedding" else StructuredRoleReader(cfg, provider)


def cmd_check() -> int:
    cfg = load_config(ROOT)
    print(
        json.dumps(
            {
                "event_status": "HOLD",
                "default_mode": cfg.default_mode,
                "allow_external_api": cfg.allow_external_api,
                "timeout_secs": cfg.timeout_secs,
                "max_passages": cfg.max_passages,
                "runs_per_model": cfg.runs_per_model,
                "local": {
                    "l1_gguf": {"configured": cfg.l1_configured},
                    "l2_http": cfg.l2.public_summary() if cfg.l2 else {"configured": False},
                },
                "api": {
                    "primary": cfg.api_primary.public_summary() if cfg.api_primary else {"configured": False},
                    "secondary": cfg.api_secondary.public_summary() if cfg.api_secondary else {"configured": False},
                },
                "warnings": list(cfg.warnings),
            },
            indent=2,
        )
    )
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    cfg = load_config(ROOT)
    mode = args.backend
    if mode in {"api", "hybrid"} and not cfg.allow_external_api:
        sys.stderr.write("External API disabled. Set KAIROS_ALLOW_EXTERNAL_API=1 in .env.local.\n")
        return 2
    readers = []
    if mode in {"local", "hybrid"}:
        if not cfg.l2:
            sys.stderr.write(
                "LOCAL_LLM_BASE_URL and LOCAL_LLM_MODEL required for CLI local HTTP mode "
                "(use `.\\Kairos.ps1 score` for pinned L1 GGUF models).\n"
            )
            return 2
        readers.append(({**cfg.l2.public_summary(), "backend": "local", "api_parity": False}, _make_reader(cfg, cfg.l2, args.method)))
    if mode in {"api", "hybrid"}:
        if not cfg.api_primary:
            sys.stderr.write("No cloud API provider configured in .env.local.\n")
            return 2
        readers.append(
            ({**cfg.api_primary.public_summary(), "backend": "api", "api_parity": False}, _make_reader(cfg, cfg.api_primary, args.method))
        )
        if mode == "api" and cfg.api_secondary:
            readers.append(
                (
                    {**cfg.api_secondary.public_summary(), "backend": "api", "api_parity": False},
                    _make_reader(cfg, cfg.api_secondary, args.method),
                )
            )
    bundle = json.loads(args.input.read_text(encoding="utf-8-sig"))
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    dest = args.output or (ROOT / "runs" / f"llm-{mode}-{ts}")
    result = run_bundle(bundle, dest, mode=mode, readers=readers, cfg=cfg, input_path=args.input)
    print(json.dumps({"output": str(dest), "summary": result["summary"]}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="Inspect configured local/API LLM backends without exposing secrets")
    sc = sub.add_parser("score", help="Run advisory role classification over a blind bundle")
    sc.add_argument("input", type=Path)
    sc.add_argument("--output", type=Path, default=None)
    sc.add_argument("--backend", choices=("local", "api", "hybrid"), required=True)
    sc.add_argument("--method", choices=("structured", "embedding"), default="structured")
    args = parser.parse_args(argv)
    return cmd_check() if args.cmd == "check" else cmd_score(args)


if __name__ == "__main__":
    raise SystemExit(main())
