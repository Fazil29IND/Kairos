"""Cross-platform Kairos CLI launcher (Windows, Linux, and macOS)."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def _py_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    paths = [str(ROOT / "src"), str(ROOT / "src/cli")]
    runtime = ROOT / "runtime"
    if runtime.is_dir():
        paths.insert(0, str(runtime))
    env["PYTHONPATH"] = os.pathsep.join(paths)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    if extra:
        env.update(extra)
    return env


def _run(cmd: list[str], *, env: dict[str, str] | None = None) -> int:
    return subprocess.call(cmd, cwd=ROOT, env=env)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=(
            "web",
            "verify",
            "test",
            "doctor",
            "contracts",
            "llm-check",
            "score-llm",
            "shadow-v4",
            "anchor",
            "clean",
            "demo-sync",
        ),
    )
    parser.add_argument("args", nargs=argparse.REMAINDER)
    ns = parser.parse_args(argv)
    py = sys.executable
    env = _py_env()
    if ns.action == "web":
        dist = ROOT / "web/dist/index.html"
        if not dist.is_file():
            if not (ROOT / "web/node_modules").is_dir():
                rc = _run(["npm", "--prefix", "web", "ci"])
                if rc:
                    return rc
            rc = _run(["npm", "--prefix", "web", "run", "build"])
            if rc:
                return rc
        return _run(["cargo", "run", "--locked", "--bin", "server"])
    if ns.action == "verify":
        return _run([py, "-B", "tools/check_repo.py"], env=env)
    if ns.action == "contracts":
        return _run([py, "-B", "tools/check_contracts.py"], env=env)
    if ns.action == "doctor":
        return _run([py, "-B", "tools/doctor.py"], env=env)
    if ns.action == "test":
        return _run([py, "-m", "unittest", "discover", "-s", "tests", "-v"], env=env)
    if ns.action == "llm-check":
        return _run([py, "-m", "llm.cli", "check"], env=env)
    if ns.action == "score-llm":
        return _run([py, "-m", "llm.cli", "score", *ns.args], env=env)
    if ns.action == "shadow-v4":
        return _run([py, "-m", "llm.shadow_v4", *ns.args], env=env)
    if ns.action == "anchor":
        return _run([py, "-B", "tools/anchor_audit.py", *ns.args], env=env)
    if ns.action == "clean":
        return _run([py, "-B", "scripts/clean.py", *ns.args], env=env)
    if ns.action == "demo-sync":
        return _run([py, "-B", "tools/sync_demo_assets.py", *ns.args], env=env)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
