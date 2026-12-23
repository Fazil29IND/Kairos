# Kairos presentation guide

**HOLD · Controlled demonstrations only.** Kairos replays synthetic evidence and computes advisory results. Only people assess delivery. Never enter real event submissions, identifying details or real ballots into the presentation. The API validates examples in memory. The download button creates a local file only after validation.

## Seven-minute rehearsal

Select **Present** on the overview. Use **←** and **→** to change chapters, **N** to toggle notes and **Esc** to dismiss notes or exit. Speaker notes appear on the same screen as the slides. Form fields keep their normal keyboard controls.

| Time | Chapter | Demonstration |
| --- | --- | --- |
| 0:00 | Overview | Start with the mean of 3. Show the scores of 5 and 1 behind it. Select stages in the pipeline to explain when models and people participate. |
| 0:40 | Model evolution | Select **Blanked** and **Reversed**. The citation changes while the scores stay fixed. Trace the move to passage roles, paired context and separate auxiliary evidence. |
| 1:25 | Pilot case | Select the final transcript segment. Listen to the phrase “as shelter” at 20–24 seconds. Compare the two sequential reservations with the unsupported scale claim. Show the MiniLM matches and a reader heatmap. |
| 2:30 | Scoring sandbox | Enable baseline, independent replication and a declared limit. Remove a core role and explain the changing score and null eligibility. Switch to pitch to demonstrate the exception rule. |
| 3:20 | Security lab | Try the clean and base64 samples. Select record 9, flip a character and restore it. Show the recomputed digest and the reference head stored in the archive. |
| 4:10 | Cohort analysis | Try zero, then raise the illustrative limit. Review still includes flagged cases. Open Team #129. Both readers agreed before and after a shared mistake was corrected. The same 30 projects informed the revision and rerun. |
| 5:00 | Judge & WS8 | Show the empty blind form and explain independent lock before comparison. In **WS8 math**, load the illustrative Plan example. Tied modules produce 45 and 55. A separate 40% share of 25 plus 60% of 75 gives 55. No policy is approved. |
| 6:10 | Verification | Show the zero judge count. Close on the required ten matched projects with three to five blind judges, organizer policy decisions, bias sign-off, WS1–WS6 and WS9, and the outstanding load and week-later tests. |

## Local operation

Use Node.js 24, npm and stable Rust with a native linker. Run these commands at the repository root.

```sh
npm --prefix web ci
npm --prefix web run build
cargo run --locked --bin server
```

The loopback server serves [the built site](http://127.0.0.1:3001/) and [API health](http://127.0.0.1:3001/api/health). For frontend development, start `npm --prefix web run dev` in a second terminal. Vite proxies the API to port 3001. All fonts, media and interactive computations work locally. The repository and prior-project links require internet access.

### Offline Windows copy

After a frontend production build, run `cargo build --locked --release --bin server`, then `python -B tools/package_presentation.py`. Extract `rehearsal/Kairos-offline.zip` on the presentation computer. Start `server.exe` and open the local site above. Keep the extracted folders together. Close an earlier server on port 3001 before starting the copy. Press Ctrl+C in the server window to stop it.

For projection backups, run `$env:CAPTURE='1'` and then `npm --prefix web test` in PowerShell. Screenshots in `rehearsal/` use the screen width and chapter number in their names.

## Verification and provenance

```sh
cargo test --locked
cargo clippy --workspace --all-targets --locked -- -D warnings
npm --prefix web run build
npm --prefix web test
python -B tools/check_repo.py
```

The browser tests use installed Chrome. For a Playwright browser, run `npx playwright install chromium` from `web/` and set `BROWSER_CHANNEL=chromium`. The tests start the loopback server if needed. Follow the [Python quick start](../README.md#quick-start) for the 86 Python tests.

The build consumes the committed [snapshots](../web-data), media, and [archived pilot records](../archive/reports). The server embeds the original lock, JSONL and summary directly. It checks the canonical lock digest, record sequence, previous digest, record digest, count and final head. The stored head anchors this demonstration. Independent retention remains an event requirement.

Only a checkout with the reviewed local `runs/final-verification/` can regenerate the full export. The [exporter](../tools/export_web_data.py) checks Tier 1, all 53 implementation hashes and the relevant local file digests. It selects the v2 archived decisions, v2.5 and v3 local comparisons, benchmark fields, reviewed [case interpretations](../Kairos%20Explanation.md), rubric, fixture media and [review brief](Kairos_Scoring_Review.pdf). Run `python -B tools/export_web_data.py --check` to verify byte equality. Omit `--check` to regenerate. Rebuild Rust after changing an embedded file. The exporter also generates a Python reference fixture for the Rust tests, outside the public directory.

## API guide

All paths start with `/api/`. The service returns an `X-Kairos-Event-Status: HOLD` header. POST requests require JSON up to 256 KiB. Invalid inputs produce a structured error with a null result.

| Method and path | Input or result |
| --- | --- |
| GET `health`, `overview` | Mode, snapshot digests, metrics and release gates |
| GET `rubric`, `pilot`, `v1-probe`, `benchmarks` | Proposed anchors, archived evidence, probe outputs and synthetic checks |
| GET `cohort` | Optional `limit` from 0 to 4. Omission leaves threshold counts unset. |
| GET or POST `audit/verify` | GET returns the full log and checks. POST accepts an `audit` JSONL string and identifies the first mismatch. |
| POST `sandbox/evaluate` | Supply `area`, `evidence`, source-linked `claims`, four-role `readings` and optional `verified` links. See the [scenario builder](../web/src/pages/Sandbox.tsx). |
| POST `sandbox/screen` | Supply a `text` string for the supplemental tripwire. |
| POST `judge/validate` | Supply the seven-field `record` from the blind form, `ai_pitch` and `gap_limit`. The lock is a UI safeguard. No authentication or ballot storage is provided. |
| POST `ws8/simulate` | Operations include `normalize`, `blend`, `correlation`, `combine` and `calibrate`. The [input types](../crates/kairos-core/src/aggregation.rs) specify all fields. Full panel operations require complete matrices, and combine checks reasons on each raw gap. |

## Localhost & Dual-LLM Setup

Run directly from a clean GitHub clone with no cloud hosting required. Copy [`.env.example`](../.env.example) to `.env.local` (gitignored) only if enabling live local or cloud API LLM readers.

```sh
# Linux / macOS
./scripts/start.sh

# Windows PowerShell
.\Kairos.ps1 web
```

The default mode is **`replay`** (embedded snapshots, zero API keys, zero model downloads, zero external network calls).

| Mode | Configuration in `.env.local` | Notes |
| --- | --- | --- |
| **`replay`** *(default)* | None | Pure deterministic replay on `http://127.0.0.1:3001/` |
| **`local` (L1 — GGUF)** | `WS_MODELS=./models` (+ `requirements-live.txt` + `fetch_models.py`) | Offline `Qwen3-0.6B` + `SmolLM2-360M` full-logit `evidence-roles-v3` |
| **`local` (L2 — HTTP)** | `LOCAL_LLM_BASE_URL=http://127.0.0.1:11434/v1` and `LOCAL_LLM_MODEL=...` | Loopback-only Ollama, LM Studio, or `llama-server` (redirects disabled) |
| **`api`** | `KAIROS_ALLOW_EXTERNAL_API=1`, `LLM_PROVIDER` (`openai_compat` \| `gemini` \| `anthropic`), `LLM_MODEL`, and key | Server-side only; keys never leave localhost; stamped `api_parity: false` |
| **`hybrid`** | Configure both Local (L1 or L2) and Cloud API with `KAIROS_ALLOW_EXTERNAL_API=1` | Runs 1 local + 1 API model side-by-side; stamps `mixed_backend: true` |

From the CLI, inspect configured backends with `.\Kairos.ps1 llm-check` (or `PYTHONPATH=src python -m llm.cli check`) and score a blind bundle into `runs/llm-*` with `.\Kairos.ps1 score-llm -InputPath <bundle.json> -LlmBackend api|local|hybrid`.

> **Security invariants:** Injection screening runs **before** any LLM call (quarantined text never leaves the machine). `/api/llm/*` enforces loopback `Host`/`Origin` checks, disables HTTP redirects, redacts API keys, and keeps `eligible_score: null` and `event_status: "HOLD"`. Cloud API chat models do not expose full-vocabulary logits, so API/hybrid modes are never labeled equivalent to locked Tier 1 GGUF runs.
