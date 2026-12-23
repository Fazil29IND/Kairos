"""Friendly machine capability report for clean GitHub clones and full local setups."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from llm.config import load_config  # noqa: E402


def main() -> int:
    cfg = load_config(ROOT)
    report = {
        "event_status": "HOLD",
        "toolchains": {
            "python": sys.version.split()[0],
            "node": shutil.which("node") is not None,
            "npm": shutil.which("npm") is not None,
            "cargo": shutil.which("cargo") is not None,
            "docker": shutil.which("docker") is not None,
        },
        "modes": {
            "replay": True,
            "local_l1_gguf": cfg.l1_configured,
            "local_l2_http": cfg.l2 is not None,
            "cloud_api": cfg.api_primary is not None and cfg.allow_external_api,
            "hybrid": (cfg.l1_configured or cfg.l2 is not None) and cfg.api_primary is not None and cfg.allow_external_api,
        },
        "local_only_assets": {
            "models_dir": (ROOT / "models").is_dir(),
            "runtime_dir": (ROOT / "runtime").is_dir(),
            "runs_dir": (ROOT / "runs").is_dir(),
            "files_sha256": (ROOT / "files.sha256").is_file(),
            "full_audit_ready": (ROOT / "runs/final-check/inventory.json").is_file() and (ROOT / "files.sha256").is_file(),
            "export_snapshot_ready": (ROOT / "runs/final-verification/checksums.json").is_file(),
        },
        "warnings": list(cfg.warnings),
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
