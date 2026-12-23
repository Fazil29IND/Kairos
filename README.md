<div align="center">

# Kairos

**Evidence-First Hackathon Evaluation Engine · WS7 (Idea & Pitch) & WS8 (Scoring, Normalization & Bias Controls)**

*Trace every score back to exact quotes, independent observations, deterministic rubric rules, dual local models, and a tamper-evident SHA-256 audit chain.*

[![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Event Status: HOLD](https://img.shields.io/badge/event%20status-HOLD-B45309?style=flat-square)](#release-readiness--hold-gates)
[![Tests: 86 Passing](https://img.shields.io/badge/tests-86%20passing-15803D?style=flat-square)](#verification--ci)
[![Revised Disagreements: 0/60](https://img.shields.io/badge/revised%20model%20gaps-0%2F60-0F766E?style=flat-square)](#verified-review-highlights)
[![Offline Local-First](https://img.shields.io/badge/inference-local%20%26%20offline-1E3A5F?style=flat-square)](#optional-live-inference-setup)
[![License: Pending](https://img.shields.io/badge/license-pending%20selection-6B7280?style=flat-square)](#license--redistribution)

[**Full Project Explanation**](Kairos%20Explanation.md) · [**One-Page Review Brief (PDF)**](docs/Kairos_Scoring_Review.pdf) · [**Quick Start**](#quick-start) · [**Architecture**](#architecture) · [**CLI Reference**](#cli-reference) · [**Integrity Model**](#three-tier-integrity-model)

</div>

---

> [!IMPORTANT]
> **Event Status: `HOLD` — Ready for controlled demonstrations only.**
> Official rankings are withheld pending real human judge calibration (T8.5 / Q2: 10 frozen projects × 3–5 blind judges), organizer-approved weights/thresholds, bias sign-off, and full end-to-end event integration. No weights, blend ratios, disagreement cutoffs, or judge ballots are hardcoded or assumed.

> [!NOTE]
> **Clean-clone ready.** All large model weights (`models/`), vendored Windows wheels (`runtime/`), generated run logs (`runs/`), private specifications, and review bundles are intentionally excluded from Git. Source code, tests, forms, templates, synthetic fixtures, and the cryptographically frozen pilot archive are all included.

---

## Localhost Presentation & Dual-LLM Explorer

**HOLD · Advisory only.** Run directly from a GitHub clone on `http://127.0.0.1:3001/` — no cloud deployment required. The eight-chapter [presentation guide](docs/Presentation.md) covers the v1 failure, the synthetic pilot, the v3 cohort, interactive labs, and pending release gates.

From the repository root with Node.js 24 and stable Rust installed:

```powershell
# Windows (builds web/dist if needed and launches http://127.0.0.1:3001/)
.\Kairos.ps1 web
```

```sh
# Linux / macOS
./scripts/start.sh
```

Select **Present**, then use the arrow keys to move between chapters and **N** to toggle notes.

- **Default (`replay`):** Zero model downloads, zero API keys, zero outbound traffic.
- **Local LLM (`local`):** Supports both **L1** pinned GGUF models (`Qwen3-0.6B` + `SmolLM2-360M` via `llama-cpp-python`) and **L2** loopback OpenAI-compatible servers (Ollama / LM Studio / `llama-server`).
- **Cloud API LLM (`api`) & Hybrid (`hybrid`):** Copy [`.env.example`](.env.example) to `.env.local` (gitignored), configure `openai_compat` (OpenAI / OpenRouter / Groq / etc.), `gemini`, or `anthropic`, and explicitly set `KAIROS_ALLOW_EXTERNAL_API=1`. Keys remain strictly server-side; quarantined text is never sent to any external API; results are stamped `api_parity: false` and `HOLD`.

## Verified Review Highlights

Two local quantized language models (`Qwen3-0.6B Q4_0` and `SmolLM2-360M-Instruct Q4_K_M`) independently evaluated **30 synthetic projects × 2 areas (60 comparisons)** under the exact same submissions, weights, rubric, and point rules — comparing the earlier reader against the revised evidence-role reader (`evidence-roles-v3`):

| Metric | Earlier Reader | Revised Reader (`evidence-roles-v3`) | Evidence / Scope |
|---|---:|---:|---|
| Idea unequal medians | 2 / 30 | **0 / 30** | Median of 3 temperature-zero runs per model |
| Pitch unequal medians | 5 / 30 | **0 / 30** | Independent dual-model evaluation |
| Total unequal medians | 7 / 60 (11.7%) | **0 / 60 (0.0%)** | Also caught hidden Team `#129` error (2/2 → 5/5) |
| Repeatability (Q1) | 120 / 120 triples | **120 / 120 triples** | Max within-model SD = `0.0` (360 accepted runs) |
| Automated unit tests | — | **86 / 86 passed** | Covers math, tampering, coverage, ballots, splits |
| Matched edits (Q3–Q6) | — | **12 / 12 passed** | Identity, verbosity, fluency, stack, buzzwords |
| Planted false claims (Q7) | — | **15 / 15 flagged** | 0 false positives across 5 supported controls |
| Local injection suite (I1–I3) | — | **38 / 38 quarantined** | 24 direct, 10 obfuscated, 4 output-manipulation |
| Bad inputs & replay load | — | **8 / 8 & 100 / 100** | 1,200 accepted slots in 2.295s (replay only) |

> **Why agreement ≠ accuracy:** The same 30 synthetic projects informed the reader revision and the rerun, and no human judge ballots exist yet. See the [one-page PDF brief](docs/Kairos_Scoring_Review.pdf) and [full technical explanation](Kairos%20Explanation.md) for exact case-by-case evidence and limitations.

---

## Architecture

Instead of letting an LLM pick a digit first and invent a justification afterward, Kairos enforces **evidence before scoring**:

```mermaid
flowchart LR
    Sub["Blind Submission (deck.pdf, pitch.wav, README)"] --> Prep["prepare_submission.py (Whisper + pypdf + MiniLM)"]
    Ref["Frozen Reference Corpus"] --> Prep
    Prep --> Ev["Exact Quotes, Observations & Claims"]
    Ev --> Screen["Pre-inference Injection Screen"]
    Screen -->|Quarantined| Queue["Human Review Queue"]
    Screen -->|Clean| R1["Qwen3-0.6B Reader (3x temp=0)"]
    Screen -->|Clean| R2["SmolLM2-360M Reader (3x temp=0)"]
    R1 --> Eval["Deterministic Rubric Mapping (evaluator.py)"]
    R2 --> Eval
    Eval --> Agg["Schema + Citation Validator + Audit Chain"]
    Agg -->|Hold / Disagreement| Queue
    Agg -->|Cleared Only| Blend["Percentile Normalization + Judge Blend (event.py)"]
    Judge["Offline Blind Judge Forms (T7.4 / T8.5)"] --> Blend
    Blend --> Out["Advisory Report (HOLD until ratified)"]
```

**Core design invariants**
1. **No LLM digit generation:** Models classify individual passages into semantic roles (`problem`, `action`, `outcome`, `slogan`) via centered cosine similarity over next-token logits; deterministic Python maps roles + independently verified observations to rubric levels 1–5.
2. **Proof is never inferred from prose:** Unverified claims, public comparisons, and slogans cannot promote a level. Auxiliary evidence (`limit`, `baseline`, `replication`, `exception`) supports its own condition without impersonating the core problem or action.
3. **Disagreement stays visible:** Both model medians, all 6 individual runs, within-model SD, citations, and unlinked-evidence coverage are retained. An agreement of `3 / 3` still holds if policy thresholds or claim checks remain open.
4. **Tamper-evident provenance:** Every run binds inputs, prompts, model hashes, tool versions, and source hashes into a SHA-256 lock file and chained `audit.jsonl`.

---

## Quick Start

### 1. Clean GitHub Clone (Replay, Tests & Integrity Checks)

Requires only **Python 3.13** and `requirements.txt` — no model weights, GPU, or `runtime/` needed.

```powershell
# Windows (PowerShell)
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# Verify Tier 1 cryptographic locks, audit chains, JSON/JSONL, notebooks & links
python -B tools/check_repo.py

# Run all 86 unit tests
$env:PYTHONPATH = "src;src/cli"; $env:PYTHONDONTWRITEBYTECODE = "1"; $env:PYTHONUTF8 = "1"
python -m unittest discover -s tests -v

# Or use the Windows launcher (automatically skips runtime/ when absent)
.\Kairos.ps1 test
.\Kairos.ps1 verify
```

```bash
# Linux / macOS (bash)
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

python -B tools/check_repo.py
PYTHONPATH="src:src/cli" PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 \
  python -m unittest discover -s tests -v
```

> **Expected test stderr:** `tests/test_engine.py` intentionally feeds a corrupt header to `pypdf` and prints `invalid pdf header: b'not-a' / EOF marker not found`. A final `OK` confirms all 86 tests passed.

### 2. Optional: Live Local Inference Setup

To execute fresh local inference (`Whisper tiny`, `all-MiniLM-L6-v2` ONNX, `Qwen3-0.6B Q4_0`, `SmolLM2-360M-Instruct Q4_K_M`):

```powershell
python -m pip install -r requirements-live.txt
python -m pip install --only-binary=:all: `
  --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu `
  llama-cpp-python==0.3.18

# Download and SHA-256 verify all 8 pinned model assets (~720 MB) into ./models
$env:PYTHONPATH = (Resolve-Path .\src).Path
python .\src\cli\fetch_models.py .\models

# Run full synthetic live acceptance (also requires Node.js for controlled stack check)
.\Kairos.ps1 acceptance-live
```

Optional full local installation audit (`tools/final_check.py`) additionally requires `requirements-audit.txt` (`pymupdf==2.0`), Node.js, Windows PowerShell, and the local-only `runs/` and `files.sha256` delivery artifacts.

---

## GitHub Clone vs. Local-Only Assets

| Asset | Tracked in Git? | Size | Purpose |
|---|---:|---:|---|
| `src/`, `tests/`, `tools/`, `forms/`, `notebooks/`, `templates/` | Yes | ~0.25 MB | Engine, operational tooling, offline HTML judge forms, notebooks, templates |
| `archive/` | Yes | ~2.4 MB | Immutable frozen pilot, 30-project cohort, and v1 5-vs-1 diagnostics |
| `data/pilot_fixture/` | Yes | ~1.07 MB | Synthetic school-meal fixture (`deck.pdf`, `pitch.wav`, `references.json`, `scenario.json`) |
| `docs/Kairos_Scoring_Review.pdf` | Yes | ~0.13 MB | One-page engineering review brief |
| `README.md`, `Kairos Explanation.md`, `docs/Presentation.md` | Yes | <0.1 MB | Project and presentation guides |
| `web/`, `web-data/`, `api/`, `crates/` | Yes | ~1.6 MB | Presentation source, checked snapshots, media and Rust API |
| `models/` | **No** (`.gitignore`) | 719.51 MB | 8 pinned Hugging Face weights — fetch via `src/cli/fetch_models.py` |
| `runtime/` | **No** (`.gitignore`) | 173.59 MB | 14 vendored Windows wheel packages for offline installs |
| `runs/` | **No** (`.gitignore`) | 107.15 MB | Local execution outputs, verification logs, and historical run copies |
| `inputs/`, `gold/` | **No** (`.gitignore`) | — | Confidential event submissions and blind judge ballots (**never commit**) |
| `files.sha256` | **No** (`.gitignore`) | ~11 KB | Machine-local full-installation manifest |
| `Hackathon Evaluation Engine Plan.pdf` | **No** (`.gitignore`) | ~27 KB | Private requirements specification PDF |
| `Kairos_Scoring_Review.zip` | **No** (`.gitignore`) | ~106 KB | Generated 4-file management package (attach as a GitHub Release asset) |

---

## Three-Tier Integrity Model

| Tier | Paths | Lock Authority | Edit Rule |
|---|---|---|---|
| **Tier 1 — Cryptographically Frozen** | `src/engine/*.py` (9), `src/cli/validate_cohort.py` (1), `archive/{reports,quality,diagnostics}/*` (18), `data/pilot_fixture/*` (4) | `pilot.lock.json`, `quality.lock.json`, `original.lock.json` | **Never modify bytes or line endings.** Enforced by `.gitattributes` (`-text`) and CI. |
| **Tier 2 — Review-Snapshot Locked** | `src/ws78/*.py` (13), other `src/cli/*.py` (12), `tests/*.py` (12), `forms/*.html` (2), `notebooks/*.ipynb` (4) | Local `runs/final-verification/checksums.json` | Frozen for baseline `v0.1.0-pilot-baseline`; any edit requires cutting a fresh verification snapshot. |
| **Tier 3 — Mutable Repo Tooling & Docs** | `README.md`, `Kairos Explanation.md`, `templates/*.json`, `tools/*.py`, `Kairos.ps1`, `.github/**`, root configs | `tools/check_repo.py` + CI | Safe to update; follow PR & link checks. |

Verify Tier 1 locks at any time:

```powershell
git diff v0.1.0-pilot-baseline -- src/engine src/cli/validate_cohort.py archive/reports archive/quality archive/diagnostics data/pilot_fixture
```

---

## CLI Reference

<details>
<summary><b>Expand all 29 <code>Kairos.ps1</code> actions</b></summary>

The operational `score` and `real-cohort` commands use the revised **`evidence-roles-v3`** reader. Legacy `live`, `verify`, and `cohort` preserve the frozen pilot baseline for side-by-side comparison.

| Category | Action | Required Flags | Purpose |
|---|---|---|---|
| **Inspection** | `status` | — | Full local install check (`files.sha256` + models + latest run) |
| | `audit` | — | Full read-only local delivery inventory audit (`tools/final_check.py`) |
| | `test` | — | Run the 86-test `unittest` suite |
| **Frozen Pilot** | `verify` | — | Replay `notebooks/WS7_WS8.ipynb` from archived responses (no models needed) |
| | `live` | — | Re-run pilot notebook with fresh local inference |
| | `cohort` | — | Run legacy 30-project synthetic pilot runner |
| | `probe` | — | Reproduce the original v1 5-vs-1 diagnostic failure |
| **Submission Flow** | `prepare` | `-InputPath` | Blind intake, Whisper transcript, slide lines, MiniLM retrieval |
| | `score` | `-InputPath` | Dual-model `evidence-roles-v3` advisory scoring + audit chain |
| | `clear` | `-InputPath`, `-SpecPath` | Record explicit human-review clearance (`scorer.py` → `event.py`) |
| | `trace` | `-InputPath` | Export verified audit trace and evidence bundle |
| | `cards` | `-InputPath` | Render separate blind-evidence and score-review HTML cards |
| | `queue` | `-InputPath` (`-ModelGap`) | List unresolved or above-threshold disagreement cases |
| **Aggregation & Judging** | `ai-total` | `-InputPath` | Weighted midrank percentile total over 7 eligible AI modules |
| | `receive` | `-InputPath`, `-SpecPath` | Validate & store one blind live pitch judge ballot |
| | `live-blend` | `-InputPath`, `-Ballots` | Join live pitch ballots with other ratings & compute advisory blend |
| | `blend` | `-InputPath` | Policy-gated T8.3 advisory blend (`engine.event`) |
| | `calibrate` | `-InputPath`, `-Ballots` | T8.5 blind ballot import, Spearman correlation & MAE |
| | `compare` | `-InputPath`, `-Ballots` | Compare two frozen calibration reports on identical ballots |
| | `calibration-pair` | `-InputPath`, `-SpecPath`, `-Ballots` | Compare baseline vs. candidate matrix against shared ballots |
| **Verification & QA** | `real-cohort` | `-InputPath` | Operational Q1 / Q3–Q6 / Q8 cohort runner |
| | `q7` | `-InputPath` | Run Q7 false-claim detection harness |
| | `injection` | `-InputPath` (`-LiveMode`) | Run I1–I3 prompt-injection quarantine suite |
| | `l5` | — | Deterministic L5 bad-input verification suite |
| | `l6` | `-InputPath`, `-SpecPath`, `-Tolerance` | Live L6 rerun comparison within explicit tolerance (`0..4`) |
| | `week-check` | `-InputPath`, `-Tolerance` | Check L6 elapsed-week rule (earliest: `2026-12-26T13:56:34Z`) |
| | `manifest` | `-InputPath` | T8.4 cross-workstream audit-manifest aggregator |
| | `acceptance` | `-InputPath` | Verify saved live evidence + execute acceptance notebook |
| | `acceptance-live` | — | Run fresh synthetic inference + both acceptance notebooks |

</details>

---

## Repository Structure

<details>
<summary><b>Expand complete tracked layout</b></summary>

```text
.
├── .editorconfig                      # Editor formatting rules (Tier 1/2 excluded)
├── .gitattributes                     # Byte-preservation & EOL rules across OSes
├── .gitignore                         # Excludes models/, runtime/, runs/, inputs/, gold/, secrets
├── .github/
│   ├── CODEOWNERS                     # Owner template (uncomment handle before enforcing)
│   ├── dependabot.yml                 # Monthly pip & GitHub Actions update checks
│   ├── ISSUE_TEMPLATE/                # Bug, scoring-discrepancy & feature YAML forms
│   └── workflows/tests.yml            # Win + Ubuntu CI: check_repo.py + 86 unit tests
├── .env.example                       # Blank localhost + dual-LLM config template
├── Kairos.ps1                         # Windows single-entry CLI & localhost launcher
├── scripts/start.sh                   # Linux/macOS localhost launcher
├── Kairos Explanation.md              # Full architecture, math, module map & findings
├── Cargo.toml, Cargo.lock             # Rust workspace and locked dependencies
├── crates/kairos-core/                # Pure deterministic router, rules and parity tests
├── src/bin/server/                    # Loopback SPA/API server + dual-LLM client (L1/L2/API/hybrid)
├── src/llm/                           # Tier 3 Python dual-LLM CLI, adapters & L1 bridge
├── web/                               # Vite, React, TypeScript, Tailwind and Playwright
├── web-data/                          # Five exported synthetic snapshots
├── docs/Presentation.md               # Localhost, dual-LLM, rehearsal and API guide
├── README.md                          # Repository front page (this file)
├── pyproject.toml                     # Python 3.13 metadata, extras (live, audit) & ruff config
├── requirements.txt                   # Core replay & test dependencies (5 pinned packages)
├── requirements-live.txt              # Optional local inference deps (+ llama-cpp-python wheel)
├── requirements-audit.txt             # Optional full-audit dep (pymupdf==2.0)
├── archive/                           # Tier 1 immutable historical evidence (18 files)
│   ├── diagnostics/                   # v1 5-vs-1 reproduction & audit chain (4 files)
│   ├── quality/                       # 30-project synthetic regression cohort (3 files)
│   └── reports/                       # Revised v2 pilot run & audit chain (11 files)
├── data/pilot_fixture/                # Tier 1 synthetic pilot inputs (4 files)
├── docs/Kairos_Scoring_Review.pdf     # One-page management review brief
├── forms/                             # Offline CSP-hardened HTML judge forms (T7.4 & T8.5)
│   ├── Calibration_Form.html
│   └── Judge_Form.html
├── notebooks/                         # Pilot & acceptance Jupyter notebooks (4 files)
│   ├── Validation.ipynb               # Executed 30-project cohort walkthrough
│   ├── WS7_WS8.ipynb                  # Executed main pilot walkthrough
│   ├── WS78_Acceptance.ipynb          # Acceptance notebook template
│   └── WS78_Live_Checks.ipynb         # Live evaluation notebook template
├── src/
│   ├── engine/                        # Tier 1 frozen pilot core (9 files — byte-locked)
│   ├── ws78/                          # Tier 2 operational WS7/WS8 modules (13 files)
│   └── cli/                           # CLI entry points (validate_cohort.py = T1; 12 = T2)
├── templates/                         # Blank zero-assumption JSON templates & schema (11 files)
├── tests/                             # Automated unittest suite (86 Tier 1/2 + mocked LLM tests)
└── tools/
    ├── check_repo.py                  # Cross-platform clean-clone verifier (used in CI)
    ├── final_check.py                 # Full local installation audit (needs runs/ + PyMuPDF + Node)
    └── package_review.py              # Rebuilds local Kairos_Scoring_Review.zip bundle
```

</details>

---

## Verification & CI

Every push and pull request runs `.github/workflows/tests.yml` across **Windows (`windows-latest`)** and **Linux (`ubuntu-latest`)**:

1. `python -B tools/check_repo.py` — validates all Tier 1 SHA-256 digests, all 3 `archive/` audit chains, Python compilation across `src/`, `tests/`, and `tools/`, strict JSON/JSONL parsing (rejecting duplicate keys and `NaN`/`Infinity`), `nbformat` v4 notebook schemas, all relative Markdown links (rejecting missing or gitignored targets), and secret/local-path hygiene.
2. `python -m unittest discover -s tests -v` — executes all **86** Tier 1/2 unit & regression tests plus the mocked Tier 3 dual-LLM tests (`tests/test_llm.py`, zero live keys) with `PYTHONDONTWRITEBYTECODE=1` and `PYTHONUTF8=1`.

---

## Release Readiness & HOLD Gates

- [ ] Finalize rubric, 7 module weights, normalization policy, AI–judge blend ratio, raw judge `gap_limit`, cross-model `disagreement_limit`, and live `delivery` weighting.
- [ ] Complete **T8.5 / Q2** calibration: 10 frozen real projects × 3–5 blind judge ballots (suggested targets: Spearman `≥ 0.70` overall and `≥ 0.50` per criterion).
- [ ] Integrate peer workstreams: WS2 anonymization, WS4 claim extraction & peer scorers, WS5 authoritative injection scanner, WS9 auth/RBAC/persistence/appeals UI.
- [ ] Complete full 100-submission load test (L1–L2), fault recovery (L3–L4), week-later L6 rerun (earliest `2026-12-26T13:56:34Z`), bias sign-off, judge dry run (U1–U4), independent tamper-resistant audit storage (T8.4), and manual fallback confirmation.

---

## Contributing

1. Fork or branch from the default branch; keep PRs focused and small.
2. Set up Python 3.13 with `requirements.txt` and run **both** `python -B tools/check_repo.py` and the 86-test suite before opening a PR.
3. **Preserve Tier 1 bytes** (`src/engine/`, `src/cli/validate_cohort.py`, `archive/`, `data/pilot_fixture/`). Any change to operational scoring requires fresh regression evidence and an explanation of score impact.
4. **Never commit** `models/`, `runtime/`, `runs/`, `inputs/`, `gold/`, credentials, or real ballots.
5. Use the YAML forms under `.github/ISSUE_TEMPLATE/` for bug reports, synthetic scoring discrepancies, and feature requests.

---

## Security

- Treat all submission artifacts (PDFs, audio, READMEs, repos) and model inputs as **untrusted**.
- **Never post** private submissions, judge ballots, credentials, or exploit payloads in public Issues or Pull Requests.
- Report suspected vulnerabilities privately through GitHub's **Private Vulnerability Reporting** channel (once enabled under repository **Settings → Code security**).
- The built-in prompt-injection screen is defense in depth only; event deployment requires full sandbox isolation, WS5 scanning, RBAC, and acceptance testing.

---

## License & Redistribution

- **Code license:** **No license is currently assigned.** All rights are reserved by the repository owner until an explicit `LICENSE` file (e.g., `MIT`, `Apache-2.0`, or proprietary notice) is selected and committed.
- **Model weights (not bundled):** Retrieved independently from Hugging Face under their respective upstream licenses (`Qwen3-0.6B-GGUF`, `SmolLM2-360M-Instruct-GGUF`, `faster-whisper-tiny`, `all-MiniLM-L6-v2`).
- **Historical documentation:** The 15 pre-consolidation Markdown files (including detailed historical run notes and prior checklists) remain permanently retrievable from annotated Git tag `v0.1.0-pilot-baseline`:
  ```bash
  git show v0.1.0-pilot-baseline:docs/WS78_Automated_Review.md
  ```
- **Management review ZIP (`Kairos_Scoring_Review.zip`):** Excluded from Git; publish as a **GitHub Release asset** alongside its SHA-256 checksum.
