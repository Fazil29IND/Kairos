# Kairos Architecture Map (2-Minute Start Guide)

**Event Status: `HOLD` · Localhost-first · Zero weights or API keys in Git.**

## Layer Ownership

| Layer | Folder(s) | Edit Rule | Purpose |
| --- | --- | --- | --- |
| **Tier 1 — Frozen Baseline** | `src/engine/`, `src/cli/validate_cohort.py`, `archive/`, `data/pilot_fixture/` | **Never modify bytes** | Cryptographically locked pilot/cohort/v1 chains (`v0.1.0-pilot-baseline`). |
| **Tier 2 — Snapshot Locked** | `src/ws78/`, other `src/cli/`, original 12 `tests/*.py`, `forms/`, `notebooks/` | **Frozen** (use `tools/new_snapshot.py` for new versions) | Verified operational WS7/WS8 suite. |
| **Shared Contracts** | `contracts/` | Edit with `tools/check_contracts.py` | Single source of truth for prompts, `EXAMPLES`, `CONTRAST`, buzzwords, and external module schemas. |
| **Rust Localhost Server** | `crates/kairos-core/`, `src/bin/server/` | Pure deterministic core + thin HTTP/LLM host | Serves `web/dist`, replay API, and localhost `/api/llm/*` routes on `127.0.0.1:3001`. |
| **Python Tier 3 Extensions** | `src/llm/`, `src/security/`, `src/evaluation/`, `src/modules/`, `src/storage/` | **Primary home for new ML/eval logic** | Dual-LLM adapters, persistent L1 worker, shadow v4 reader, injection v2, calibration/leakage/stress kits, 5-module registry, opt-in SQLite store. |
| **Frontend SPA** | `web/` | Lazy-loaded chapters + Reader Mode UI | Interactive presentation explorer & labs. |
| **Local-Only Assets** | `.env.local`, `models/`, `runtime/`, `runs/`, `files.sha256` | Gitignored | Never committed; use `python tools/doctor.py` to inspect availability. |

## Ownership Rule (Preventing Future Duplication)
- Add new ML, calibration, evaluation, and module-ingestion logic in **Python** (`src/llm/`, `src/evaluation/`, `src/modules/`, `src/security/`).
- Keep **Rust `kairos-core`** strictly deterministic, pure, and network-free.
- Keep shared prompts, role definitions, and schemas inside **`contracts/`** — verified on every CI run by `tools/check_contracts.py`.

## Common One-Liners

```sh
python scripts/kairos.py doctor      # Check what works on this machine
python scripts/kairos.py web         # Build web/dist if needed & start http://127.0.0.1:3001/
python scripts/kairos.py contracts   # Verify Python <-> Rust <-> contracts/ parity
python scripts/kairos.py verify      # Full Tier 1 lock, JSON, link & secret check
python scripts/kairos.py test        # Run all mocked/offline Python unit tests
python scripts/kairos.py clean       # Preview safely reclaimable build caches (dry-run)
```
