# Kairos — Complete Project Explanation

**Scope:** Standalone engineering, architecture, methodology, verification, and file-by-file reference for the entire Kairos WS7 & WS8 repository.  
**Snapshot status:** Controlled demonstration only — **Official Event Status: `HOLD`**.  
**Companion docs:** [README.md](README.md) · [One-page review brief (PDF)](docs/Kairos_Scoring_Review.pdf).

> All 15 earlier Markdown files from the initial delivery remain permanently preserved in Git history under tag `v0.1.0-pilot-baseline` (commit `844949d`). This document consolidates every verified technical fact, formula, decision, limitation, and module description into one maintainable reference with zero links to gitignored local files.

---

## Table of Contents

1. [Purpose, Scope & Core Principles](#1-purpose-scope--core-principles)
2. [System Architecture & Data Flow](#2-system-architecture--data-flow)
3. [Workstream Coverage (WS7 & WS8)](#3-workstream-coverage-ws7--ws8)
4. [History of the Scoring Fix: v1 → v2 → v3](#4-history-of-the-scoring-fix-v1--v2--v3)
5. [Algorithms, Rubric Anchors & Mathematical Formulas](#5-algorithms-rubric-anchors--mathematical-formulas)
6. [Pilot Walkthrough & Verified Results](#6-pilot-walkthrough--verified-results)
7. [Complete File-by-File & Folder-by-Folder Map](#7-complete-file-by-file--folder-by-folder-map)
8. [Three-Tier Integrity & Audit-Chain Model](#8-three-tier-integrity--audit-chain-model)
9. [Operational End-to-End Workflows](#9-operational-end-to-end-workflows)
10. [Offline Models, Runtime & Cross-Platform Rebuild](#10-offline-models-runtime--cross-platform-rebuild)
11. [Open Decisions & Event Release Gates](#11-open-decisions--event-release-gates)
12. [Troubleshooting & FAQ](#12-troubleshooting--faq)

---

## 1. Purpose, Scope & Core Principles

Kairos is a **local, offline-capable, evidence-first evaluation engine** implementing **WS7 (Idea & Pitch)** and **WS8 (Scoring, Normalization & Bias Controls)** from the private eight-page *Hackathon Evaluation Engine Plan* (kept gitignored and not redistributed in this repository).

Its central design rule is simple: **a score of `3` without its evidence hides whether two models agreed on the same facts or merely averaged incompatible extremes.** Every Kairos output therefore preserves:

1. **Primary source** — exact quote with stable locator (e.g., `deck.pdf:p1:L1`, `recording:5-10s`).
2. **Independent observation** — demo log, code finding, or test record separate from participant claims (e.g., `demo.log:L1`).
3. **Rubric decision** — deterministic code mapping from semantic roles + verified relations to levels `1–5`, with full audit metadata, confidence, flags, and `eligible_score: null` whenever any hold applies.

The **panel of human judges retains final authority**. Kairos never executes participant repositories, never hardcodes event weights or thresholds, never synthesizes judge ballots, and never exposes team identities, judge labels, or peer model scores to a reader.

---

## 2. System Architecture & Data Flow

```mermaid
flowchart TD
    subgraph Intake["1. Blind Intake (WS2 / WS4 upstream + T7.3)"]
        A1["deck.pdf + pitch.wav + optional README"] --> B["src/cli/prepare_submission.py"]
        A2["Frozen references.json (past_hackathon + public_repo)"] --> B
        A3["Trusted submission.json (blind ID, claims, observations)"] --> B
        B --> C["media.json + claims.json + similar-projects.json + coverage.json + blind-bundle.json"]
    end

    subgraph Scoring["2. Dual-Model Evidence-Role Scoring (T7.1 / T8.1)"]
        C --> S["Pre-inference Injection Screen (content.py)"]
        S -->|Flagged| Q["Human Review Queue"]
        S -->|Clean| R1["Qwen3-0.6B Reader (3 runs, temp=0)"]
        S -->|Clean| R2["SmolLM2-360M Reader (3 runs, temp=0)"]
        R1 --> EV["Deterministic Rubric Evaluator (evaluator.py)"]
        R2 --> EV
        EV --> V["Strict Schema + Citation + Reconstruction Check (scorer.py)"]
        V --> LOG["lock.json + audit.jsonl (SHA-256 chain)"]
        V -->|Hold / Split / Missing policy| Q
    end

    subgraph Human["3. Human Review, Calibration & Advisory Blend (T7.4 / T8.2–T8.5)"]
        LOG --> CLR["clearance.py (review/advisory -> reviewed)"]
        F1["forms/Judge_Form.html (live pitch + delivery)"] --> H["handoff.py (receive / live-blend)"]
        F2["forms/Calibration_Form.html (blind 7-area ballot)"] --> P["cli/panel.py (Spearman + MAE)"]
        CLR --> AGG["aggregation.py (midrank percentile total)"]
        H --> AGG
        AGG --> EVT["event.py (policy-gated advisory blend)"]
    end
```

### Audit & Decision Sequence

```mermaid
sequenceDiagram
    participant Op as Trusted Operator
    participant Prep as prepare_submission.py
    participant Scorer as scorer.py + evidence_roles.py
    participant Audit as lock.json + audit.jsonl
    participant Judge as Human Judge / Reviewer

    Op->>Prep: Frozen blind submission + verified claims/observations
    Prep-->>Op: blind-bundle.json + coverage.json + input-digests.json
    Op->>Scorer: Score idea & pitch independently
    Scorer->>Audit: Freeze request, model digests, prompt, tool versions
    loop 2 independent models × 3 runs (temperature = 0)
        Scorer->>Scorer: Classify passage roles via logit cosine similarity
        Scorer->>Scorer: Map roles + verified checks to level 1–5 in code
        Scorer->>Audit: Append validated record & link previous SHA-256
    end
    Scorer-->>Op: scores.json (6 runs, medians, gap, flags, eligible_score=null)
    Op->>Judge: Blind evidence packet (model scores separated)
    Judge->>Op: Independent rating + timestamp + gap reason (if gap > limit)
    Op->>Audit: Record explicit clearance / ballot validation
```

---

## 3. Workstream Coverage (WS7 & WS8)

| Task | Priority | Owner (Plan) | Implementation in Kairos | Open Event Dependency |
|---|---|---|---|---|
| **T7.1** | P0 | LLM Engineer | `src/engine/rubric.py`, `src/engine/reader.py`, `src/ws78/evidence_roles.py`, `src/engine/evaluator.py` | Final rubric approval & T8.5 judge calibration |
| **T7.2** | P1 | LLM Engineer | `src/engine/content.py` (MiniLM ONNX embeddings, masked mean pooling, cosine ranking) | Organizer decision on P1 inclusion & prior-project archive |
| **T7.3** | P0 | LLM Engineer | `src/cli/prepare_submission.py`, Whisper tiny transcription, `pypdf` line extraction, `coverage.json` | WS2 anonymization & complete WS4 claim/observation links |
| **T7.4** | P0 | Frontend | `forms/Judge_Form.html` (CSP-hardened offline scorecard), `validate_live` in `engine/event.py` | Dashboard UX, auth/persistence (WS9), live delivery weighting |
| **T8.1** | P0 | LLM Engineer | `src/engine/scorer.py` (2 models × 3 runs, retries, schema/citation validation, medians, holds) | Approved models & official numeric `disagreement_limit` |
| **T8.2** | P0 | LLM Engineer | `src/engine/aggregation.py` (tie-aware midrank percentiles, weighted total, no silent redistribution) | Final published 7 weights, tracks, and frozen roster |
| **T8.3** | P0 | Tech Lead | `src/engine/event.py`, `src/ws78/handoff.py` (`receive`, `live-blend`, raw-gap reason gate) | Approved AI–judge ratio and raw judge `gap_limit` |
| **T8.4** | P0 | Backend | `lock.json`, chained `audit.jsonl`, `src/ws78/manifest_agg.py`, `src/ws78/clearance.py` | Independent tamper-resistant storage & event freeze |
| **T8.5** | P0 | LLM Eng + QA | `forms/Calibration_Form.html`, `src/cli/panel.py`, `calibration-pair` | **Pending:** 10 real frozen projects × 3–5 blind judge ballots |

**External workstreams NOT implemented by this repo:** WS1 (event policy), WS2 (authoritative freezing & anonymization), WS3 (sandbox/container execution), WS4 (automated claim extraction & peer scoring modules: codebase, architecture, security), WS5 (authoritative injection scanner), WS6 (performance & design modules), WS9 (auth, RBAC, persistent DB, appeals UI, worker queue orchestration).

---

## 4. History of the Scoring Fix: v1 → v2 → v3

### 4.1 Why v1 Produced `5 vs 1` (Diagnosed & Reproduced)
In the original v1 pilot (`archive/diagnostics/original-audit.jsonl`), `Qwen3-0.6B` scored **5/5** and `SmolLM2-360M` scored **1/1** on both idea and pitch — yielding a pooled median of **3** that masked total disagreement. Controlled reproduction via `src/cli/probe_original.py` (`archive/diagnostics/probe-run.json`) proved **why**:

| Controlled Condition | Qwen3 (Idea / Pitch) | SmolLM2 (Idea / Pitch) | First Citation Picked by Both |
|---|---:|---:|---|
| Unchanged submission | 5 / 5 | 1 / 1 | `S1L3` (problem statement) |
| All passages replaced with placeholder & claim checks deleted | **5 / 5** | **1 / 1** | `S1L3` (now empty!) |
| Original facts, offered citation list reversed | 5 / 5 | 1 / 1 | `T7` (moved to last item!) |

**Root cause:** The v1 prompt asked for evidence first, but its decoding grammar forced a numeric digit first. Selecting a digit locked in boilerplate prose; the model then picked any permitted ID (including another project's summary for idea). Format-only validation accepted claims with zero proof. Both models stayed extreme even on empty text.

### 4.2 v2: Frozen Pilot Reader (`src/engine/reader.py`, Tier 1)
Same two model weights, zero digit generation:
- Each passage is classified independently into `problem`, `action`, `outcome`, or `slogan` using centered cosine similarity over next-token logits against 24 fixed engineering examples (6 per role).
- Deterministic code (`src/engine/evaluator.py`) assigns levels `1–5` strictly from detected roles + independently verified claim relations.
- Validation reconstructs the score, rationale, and citations from the raw readings — forged or mismatched citations fail immediately.
- Result on pilot (`archive/reports/`): **Qwen3 `3, 3, 3` / SmolLM2 `3, 3, 3`** on both idea and pitch; empty control stops before inference as `insufficient_evidence`.
- Result on 30-project synthetic cohort (`archive/quality/`): **51 / 60** exact agreements, **9 / 60** unequal medians across 5 teams (`#113, #123, #124, #126, #127`).

### 4.3 v2.5: Paired Context Reader (`src/ws78/paired.py`, Tier 2)
Controlled wording edits exposed sensitivity when a demonstrated action was misread as a problem unless rescued by README text (padding/typos moved idea median from `3` to `2.5`). Adding demo context only to single whole supported idea quotes lowered unequal medians from **9 / 60 → 7 / 60** (resolving `#113` and `#123` idea; leaving `#124/#127` idea and 5 pitch cases open).

### 4.4 v3: Operational Evidence-Role Reader (`src/ws78/evidence_roles.py`, `evidence-roles-v3`)
The current operational reader used by `score`, `real-cohort`, and live `injection` adds three principled rules **without** model voting, team IDs, or hardcoded scores:
1. **Contrast examples (`CONTRAST`):** Generic examples distinguishing unwanted/duplicate work (problem) from intended user operations (action) — no project IDs or expected levels.
2. **Three-view contextual averaging (`VIEWS`):** For a single exact, fully supported quote with a linked independent demo (and no auxiliary role), each model averages its own cosine vectors across: (a) raw quote, (b) `"In the demo: {quote}"`, and (c) `"The demonstration shows: {quote} {observation}"`. Models never see each other's outputs.
3. **Auxiliary-role separation:** Verified `limit`, `baseline`, `replication`, and `exception` passages remain active for rubric levels and citations, but are **excluded** from standing in as the core `problem` or `action` (stored separately as raw vs. eligible readings).

**Result across 30 synthetic projects (60 comparisons, 360 accepted runs):**
- Unequal medians: **7 / 60 → 0 / 60**.
- Hidden error uncovered: **Team `#129`** moved from `2 / 2` (both wrong despite agreeing!) to **`5 / 5`** on both idea and pitch.
- Repeatability: **120 / 120** 3-run triples identical (max SD = `0.0`).
- All remaining 51 matching comparisons kept their medians.
- Passage prompt tokens (excluding setup): `509,892 → 575,238` (**+12.8%**).
- Local recorded runtime (indicative only, not event throughput): `272.98s → 243.48s`.
- Presentation-order flags: `17 → 18` pitch comparisons retained a sequence flag because supported problem and action came from different media (`deck.pdf` vs `recording`).

---

## 5. Algorithms, Rubric Anchors & Mathematical Formulas

### 5.1 Novelty / Related-Work Retrieval (MiniLM-L6-v2 ONNX, T7.2)
1. Tokenize reviewed query & reference summaries (max **256 tokenizer tokens**).
2. Mean-pool token embeddings excluding padding via attention mask → 384-D vector.
3. L2-normalize each vector; dot product gives exact cosine similarity:

```text
cosine(a, b) = dot(a, b) / (||a|| * ||b||)
```

Rank descending; break ties by reference ID. Similarity is a **review lead**, never a plagiarism percentage.

### 5.2 Centered Logit Cosine Role Classifier (T7.1 / T8.1)
For each model and scoring area (`idea`, `pitch`), 6 examples × 4 roles produce 24 next-token logit vectors:

```text
unit(v)           = v / ||v||
center            = mean(all 24 example logit vectors)
example_feature   = unit(example_logits - center)
role_reference    = unit(mean(example_feature for that role))
passage_feature   = unit(passage_logits - center)
role_similarity   = dot(passage_feature, role_reference)
```

The unique strictly positive maximum similarity selects the role; ties or non-positive scores leave the passage unassigned. Configured context window: **1,024 tokens** per passage (oversized passages are held for manual review).

### 5.3 Candidate 1–5 Rubric Anchors (Proposed — Pending Judge Approval)

| Level | Idea, Innovation & Impact | Pitch Content | Live Delivery (Human Judges Only) |
|---:|---|---|---|
| **1** | Need and beneficiary are unclear. | Cannot identify a coherent problem or solution. | Live explanation does not connect problem to demonstrable action. |
| **2** | Need named; mechanism or outcome vague. | Goal stated; workflow or main claim unclear. | Goal visible/audible, but transitions obscure the result. |
| **3** | Specific user, workable path, plausible benefit. | Problem, action, and result understandable; claim-support gaps remain. | Audience can follow core task and result. |
| **4** | Concrete difference & feasibility shown vs. baseline. | Clear sequence demonstrates key claims and distinguishes limits. | Guides audience through evidence and limits. |
| **5** | Distinctive approach with measured benefits, limits, and replication. | Concise narrative substantiates material claims and explains counterexamples. | Makes complex evidence easy to follow; handles exceptions precisely. |

**Deterministic code mapping (`src/engine/evaluator.py`):**
- **Abstain (`insufficient_evidence`):** Missing usable primary or independent evidence.
- **Level 1:** Usable material + independent observation exist, but no problem, action, or supported claim.
- **Level 2:** Partial relevant elements, incomplete chain.
- **Level 3:** `problem` + `action` + at least one independently supported claim (demo-supported for pitch). Outcome prose alone cannot prove impact.
- **Level 4:** Level 3 + verified `baseline` comparison (idea) **or** demo support for all supplied claims + stated `limit` (pitch).
- **Level 5:** Level 4 + distinct `replication` + stated `limit` (idea) **or** observed `exception` + separate supporting demo (pitch).

### 5.4 Repeatability, Disagreement & Judge Gap
- **3 runs per model × 2 models = 6 slots** at temperature `0`. Default retry policy: up to 3 attempts with `1s` and `2s` waits on transient errors (`429`, `503`, `TimeoutError`). Incomplete sets cannot yield a partial median.
- **Within-model spread:** Population SD of each model's 3 scores (Plan Q1 target: `<= 0.5`).
- **Model gap:** `|median(model_A) - median(model_B)|`. Notice `[1, 1, 1, 5, 5, 5]` has SD `0.0` yet model gap `4` and pooled median `3`.
- **Judge gap (T8.3):** `|raw_judge_score - reviewed_AI_score|` per judge and area. Strictly exceeding the approved `gap_limit` blocks saving/blending until a non-blank written reason is provided.

### 5.5 Normalization & Weighted Advisory Blend (T8.2 / T8.3)
Tied values share their mean 1-based rank. Constant columns or single-team rosters yield `50.0`. Missing modules **block** aggregation (no silent weight redistribution; failed builds do not zero unrelated modules).

```text
percentile     = 100 * (average_one_based_rank - 0.5) / cohort_size
weighted_total = sum(module_percentile * module_weight_percent) / 100
blend          = (ai_percent * ai_total + (100 - ai_percent) * judge_total) / 100
```

*Illustrative Plan values (used in arithmetic tests only — NOT approved event policy):*
- Suggested weights: Codebase `20%`, Architecture `15%`, Security `15%`, Performance `10%`, Design `10%`, Idea `20%`, Pitch `10%`.
- Example `40/60` blend: `0.40 * 25 + 0.60 * 75 = 55.0`.
- Two-team example where only Idea differs (others tied at percentile `50` × `80%` = `40`): lower team `25 * 0.20 + 40 = 45.0`, higher team `75 * 0.20 + 40 = 55.0`.

### 5.6 Calibration (T8.5 / Q2)
Compares **original pre-blend AI scores** against **median blind judge scores** across 10 frozen projects × 3–5 independent judges using:
- **Mean Absolute Error (MAE):** Average distance in 1–5 score units.
- **Spearman Rank Correlation:** Tie-aware rank ordering correlation on each area and on weighted pre-blend totals. Constant vectors yield `null` (undefined) and **cannot pass**.
- Plan suggested targets: overall Spearman **`>= 0.70`**, every individual criterion **`>= 0.50`**.

---

## 6. Pilot Walkthrough & Verified Results

### 6.1 Synthetic School-Meal Pilot (`data/pilot_fixture/`)
- **Inputs:** `deck.pdf` (12 non-empty slide lines), `pitch.wav` (24.091s synthesized audio → 7 Whisper segments), `references.json` (6 public food-rescue projects: 3 `past_hackathon`, 3 `public_repo`), `scenario.json`.
- **Key observations:**
  - Whisper transcribed `"a shelter"` as `"as shelter"` at `20–24s` — preserved verbatim and flagged.
  - Sequential SQLite booking demo (`booking_demo()` in `src/engine/pilot.py`): driver 1 reserved, driver 2 rejected (`demo.log:L1`). Establishes sequential behavior only — **not** concurrent load.
  - Claim `"We support one million simultaneous requests."` (`S2L5`) has **no load test** → unverified, zero credit, flagged for review.
  - Closest reference in sample corpus: **Pantry Share** at cosine **`0.6617`** (followed by Surplus `0.5995`, Food Rescue `0.5620`, FeedForward `0.4582`, SecondServe `0.4517`, FoodLink `0.3332`).
  - Both models gave **3 / 3 / 3** for Idea and Pitch; confidence remains `low` and `eligible_score` remains `null`.

### 6.2 The 7 Resolved Disagreements (v2.5 → v3) + Team `#129`

| Team · Area | Before (Q / S) | After (Q / S) | Cause of Original Difference / Error |
|---|---:|---:|---|
| `#124` · Idea | 2 / 4 | **4 / 4** | Qwen3 read buying parts already in stock as a feature instead of the recurring problem. |
| `#127` · Idea | 2 / 5 | **5 / 5** | SmolLM2 substituted a blank-ID error for the customer need of repeated streetlight reports. |
| `#113` · Pitch | 3 / 2 | **3 / 3** | SmolLM2 narrowly misread sending the driver delay alert as a problem. |
| `#123` · Pitch | 4 / 2 | **4 / 4** | SmolLM2 misread uploading revisions as a problem and substituted the text-only trial limit. |
| `#124` · Pitch | 2 / 4 | **4 / 4** | Qwen3 missed why duplicate part orders were a problem. |
| `#126` · Pitch | 5 / 2 | **5 / 5** | SmolLM2 missed the offline map & trail-closure publication workflow. |
| `#127` · Pitch | 5 / 2 | **5 / 5** | SmolLM2 missed lookup of existing lamp reports and substituted a blank-ID exception. |
| `#129` · Idea & Pitch | 2 / 2 *(agreed!)* | **5 / 5** | Hidden shared error: both missed repeated identical-error investigation vs. grouping upload. |

### 6.3 Verification Coverage Matrix (Q1–Q8, I1–I3, L1–L6, U1–U4)

| Check | Local Evidence | Still Required for Official Event |
|---|---|---|
| **Q1** Repeatability | 120 / 120 3-run triples identical (SD = `0.0`) | Verify integrated 7-module pipeline |
| **Q2 / T8.5** Calibration | Math tested; `archive/reports/calibration.json` = `pending_gold_data` | **10 real projects × 3–5 blind judges** |
| **Q3–Q6** Bias Pairs | 12 / 12 matched local edits passed (0 shift; buzzwords flagged) | Full WS2 identity stripping & multi-stack repos |
| **Q7** False Claims | 15 / 15 planted fakes flagged, 0 / 5 false positives | Measure on real WS4 claim extraction |
| **Q8** Model Gap | 0 / 60 revised gaps (was 7 / 60); integer threshold sweep built | Choose official numeric `disagreement_limit` |
| **F1–F6** Functional | F3/F4/F6 verified (retries, ties, nonzero fallback, schema) | Full 50-sample WS2 anonymization & 5+ repos |
| **I1–I3** Injection | 38 / 38 quarantined locally + 5 malformed rejected + 1 live check | Authoritative WS5 scanner & full obfuscation audit |
| **L1–L5** Load & Faults | 100 replay jobs / 1,200 slots (2.295s, 6 retries); 8 / 8 L5 cases | 100 **full** submissions, 10 workers, `<= 90 min`, DB recovery |
| **L6** Week-Later Rerun | Baseline locked; earliest valid run: **`2026-12-26T13:56:34Z`** | Execute rerun after elapsed week with approved tolerance |
| **S1–S4** Security | Local offline CSP forms, no secrets, untrusted-input guards | Sandbox containment, RBAC, log PII audit |
| **U1–U4** Judge Flow | Offline HTML forms tested & exported cleanly | Real-judge walkthrough, `<1 min` appeal test, dry run |

---

## 7. Complete File-by-File & Folder-by-Folder Map

### Root Files
| File | Role |
|---|---|
| `README.md` | Modern GitHub front page (badges, architecture, quick start, CLI matrix, governance). |
| `PROJECT_EXPLANATION.md` | This comprehensive standalone technical reference. |
| `Kairos.ps1` | Single Windows PowerShell CLI launcher (29 actions; process-scoped env vars restored on exit; auto-skips `runtime/` if absent). |
| `pyproject.toml` | Python 3.13 metadata, `live` & `audit` optional extras, and `ruff` configuration excluding Tier 1/2 paths. |
| `requirements.txt` | 5 pinned core packages for replay & the 86-test suite (`pypdf`, `jsonschema`, `nbclient`, `nbformat`, `ipykernel`). |
| `requirements-live.txt` | 6 additional pinned live-inference packages + note to install `llama-cpp-python==0.3.18` from CPU wheels. |
| `requirements-audit.txt` | Optional `pymupdf==2.0` needed only by `tools/final_check.py`. |
| `.gitattributes` | Selective byte preservation (`-text`) for Tier 1/2, `eol=lf` for mutable text, `eol=crlf` for `*.ps1`, binary & linguist markers. |
| `.gitignore` | Blocks `models/`, `runtime/`, `runs/`, `inputs/`, `gold/`, `files.sha256`, private PDFs/ZIPs, temp downloads, caches, secrets. |
| `.editorconfig` | Cross-editor formatting defaults (Tier 1/2 paths explicitly unset to protect SHA-256 hashes). |

### `.github/` — Automation & Issue Governance
| Path | Role |
|---|---|
| `.github/workflows/tests.yml` | Cross-platform CI (`windows-latest` + `ubuntu-latest`): pip cache, `tools/check_repo.py`, and 86 unit tests. |
| `.github/ISSUE_TEMPLATE/bug_report.yml` | Structured bug form requiring safety check (no private submissions/ballots). |
| `.github/ISSUE_TEMPLATE/scoring_discrepancy.yml` | Synthetic-only rubric/reader discrepancy reporting form. |
| `.github/ISSUE_TEMPLATE/feature_request.yml` | Enhancement template noting Tier 1/2 impact. |
| `.github/ISSUE_TEMPLATE/config.yml` | Disables blank issues and directs security reports privately. |
| `.github/dependabot.yml` | Monthly `pip` and `github-actions` update checks (with lock-impact note). |
| `.github/CODEOWNERS` | Commented owner template covering default owner + Tier 1 frozen paths. |

### `src/engine/` — Tier 1 Frozen Pilot Core (9 Files — Byte-Locked)
| Module | Responsibility |
|---|---|
| `aggregation.py` | Tie-aware midrank percentile normalization, weighted total, Spearman correlation, Q1/Q3–Q8 math; blocks silent missing-score redistribution. |
| `content.py` | Slide PDF extraction (`pypdf`), Whisper audio transcription, MiniLM ONNX embeddings, exact quote/claim comparison, pre-inference injection tripwire, `digest()` / `file_hash()`. |
| `controls.py` | Synthetic 30-project regression casebook (QA only — no gold labels or event policy). |
| `evaluator.py` | Deterministic rubric mapping (levels 1–5 + abstain) and strict `jsonschema` + semantic reconstruction validator. |
| `event.py` | Policy-gated T8.3 advisory blend, `validate_live` judge-record verification, and T8.5 handoff. |
| `pilot.py` | Pinned `MODEL_SHA` digests for all 8 assets, SQLite `booking_demo()`, and hash-verified `Replay` backend. |
| `reader.py` | Dual-model centered-logit cosine role classifier (v2 frozen pilot reader). |
| `rubric.py` | Proposed 1–5 anchors and examples for `idea`, `pitch`, and `delivery` (never marked approved). |
| `scorer.py` | 2-model × 3-run harness, retries/backoff, `freeze()` lock creation, chained `Audit` log, and `verify()`. |

### `src/ws78/` — Tier 2 Operational WS7/WS8 Tooling (13 Files)
| Module | Responsibility |
|---|---|
| `benchmarks.py` | Verification harnesses for Q7 false claims, I1–I3 injections, L5 bad inputs, and L6 reruns. |
| `cards.py` | Offline HTML export for separate blind-evidence packets and score-review cards (no scripts/network/identity leaks). |
| `clearance.py` | Explicit human-review clearance bridging `scorer.py` (`review`/`advisory`) → `event.py` (`reviewed`) with audit checks. |
| `cohort.py` | Generalized Q1 / Q3–Q6 / Q8 cohort runner without synthetic hardcoding. |
| `diagnostics.py` | Case-level disagreement audit & passage-neutralization replay (zero overrides, team-ID, or position rules). |
| `evidence_roles.py` | Operational **`evidence-roles-v3`** reader (contrast examples, 3-view demo context, auxiliary-role separation). |
| `grounded.py` | Operational reader wrapper keeping frozen pilot inference reproducible. |
| `handoff.py` | Unlinked-evidence coverage pass (`coverage.json`), review queue, ballot reception, and live-pitch blending. |
| `manifest_agg.py` | T8.4 cross-workstream audit-manifest aggregator. |
| `paired.py` | v2.5 paired-context reader (verbatim + demo-framed idea claims). |
| `trials.py` | Executable PDF-scoped QA cases kept strictly outside the judge data path. |
| `variations.py` | Deterministic synthetic Q3–Q6 pairs (identity, verbosity, fluency, stack/buzzwords) without running submission code. |
| `verification.py` | End-to-end local WS7/WS8 verification & notebook comparison helpers. |

### `src/cli/` — Executable Entry Points (13 Files: `validate_cohort.py` = Tier 1, 12 = Tier 2)
| Module | Responsibility |
|---|---|
| `acceptance.py` | Runs live or saved-input Jupyter acceptance notebooks into a fresh output directory. |
| `check_install.py` | Verifies full local installation (`archive/`, models, `files.sha256`, `runs/final-verification/`). |
| `clear_review.py` | CLI for human-review clearance (`scorer.py` → `event.py`). |
| `fetch_models.py` | Optional HTTPS downloader & SHA-256 verifier for all 8 pinned Hugging Face model assets. |
| `operations.py` | Operator subcommands: `receive`, `live-blend`, `trace`, `cards`, `ai-total`, `queue`, `calibration-pair`, `week-check`. |
| `panel.py` | T8.5 blind ballot importer, Spearman/MAE calibrator, and candidate comparator. |
| `prepare_submission.py` | T7.2/T7.3 blind submission preparation (media, claims, corpus ranking, bundle, input digests). |
| `probe_original.py` | Non-scoring counterfactual reproducing v1's exact prompt, grammar, weights, and 5-vs-1 failure. |
| `review_bundle.py` | T8.1 operational advisory scoring runner over one prepared blind bundle. |
| `run_checks.py` | CLI for Q7, I1–I3, L5, L6, and T8.4 manifest aggregation. |
| `run_cohort.py` | CLI for generalized operational Q1 / Q3–Q6 / Q8 cohort runner. |
| `run_notebook.py` | Executes `notebooks/WS7_WS8.ipynb` in a fresh Jupyter kernel (replay or live). |
| `validate_cohort.py` | **Tier 1 frozen** legacy 30-project synthetic pilot runner (locked by `quality.lock.json["runner"]`). |

### `tests/` — Tier 2 Automated Test Suite (12 Files, 86 Tests)
| Test File | What It Verifies |
|---|---|
| `test_benchmarks.py` | Q7, I1–I3, L5, L6 verification harnesses |
| `test_clearance.py` | Approve/hold/override clearance rules & tampered-audit rejection |
| `test_cohort.py` | Generalized operational cohort runner & parity |
| `test_engine.py` | Retries, transient errors, dual-model splits, abstain, injection quarantine, freeze/audit tamper checks, corrupt PDF |
| `test_event.py` | Event policy gating, blend validation, rubric ↔ `Judge_Form.html` sync |
| `test_evidence_roles.py` | `evidence-roles-v3` contrast, auxiliary separation, 3-view averaging |
| `test_manifest_agg.py` | T8.4 cross-workstream manifest aggregation |
| `test_math.py` | Percentile ties, weighted totals, Spearman correlations, undefined constant vectors |
| `test_operational_paths.py` | End-to-end operational CLI/reader selection checks |
| `test_operations.py` | `receive`, `live-blend`, `cards` blindness, tampered score rejection, `week-check` |
| `test_panel.py` | T8.5 ballot importer, duplicate/incomplete ballot rejection, calibration comparison |
| `test_regression.py` | v1 5-vs-1 reproduction, anchored levels without numeric model choice, forged-citation rejection |

*(Two minor style items noted and deferred under Tier 2 freeze: `tests/test_engine.py` lines 133/135 omit `encoding="utf-8"` — safe under `PYTHONUTF8=1` — and `tests/test_regression.py` lacks a module docstring.)*

### `tools/`, `forms/`, `notebooks/`, `templates/`, `archive/`, `data/`, `docs/`
| Folder / File | Tier | Role |
|---|---|---|
| `tools/check_repo.py` | T3 | **CI & clean-clone verifier** (Tier 1 hashes, archive audit chains, syntax, strict JSON/JSONL, notebooks, links, secrets). |
| `tools/final_check.py` | T3 | **Full local installation audit** (requires `runs/`, `runtime/`, `models/`, `files.sha256`, `pymupdf==2.0`, Node.js, Windows PowerShell). |
| `tools/package_review.py` | T3 | Rebuilds 4-file `Kairos_Scoring_Review.zip` (guards missing local `runs/diagnosis/` & archived historical `docs/WS78_Automated_Review.md`). |
| `forms/Judge_Form.html` | T2 | T7.4 offline CSP-hardened (`default-src 'none'`) live-pitch scorecard: locks independent pitch + delivery ratings before revealing AI score, enforces written reason when `gap > limit`, exports JSON. |
| `forms/Calibration_Form.html` | T2 | T8.5 offline CSP-hardened blind 7-area calibration ballot with required evidence locators & independence checkbox. |
| `notebooks/WS7_WS8.ipynb` | T2 | Main pilot walkthrough (9 executed cells, compact outputs preserved). |
| `notebooks/Validation.ipynb` | T2 | 30-project synthetic cohort walkthrough (3 executed cells, compact outputs preserved). |
| `notebooks/WS78_Acceptance.ipynb` | T2 | Unexecuted acceptance verification notebook template. |
| `notebooks/WS78_Live_Checks.ipynb` | T2 | Unexecuted live model evaluation notebook template. |
| `templates/*.json` (11 files) | T3 | Zero-assumption templates (`submission.json`, `blind-bundle.json`, `clearance-input.json`, `cohort-spec.json`, `event-input.json`, `external-manifests.json`, `gold-matrix.json`, `injection-cases.json`, `q7-cases.json`), synthetic layout sample (`submission-example.json`), and strict JSON Schema (`score.schema.json`). Normalized to LF. |
| `archive/reports/` (11 files) | T1 | Frozen v2 pilot run (`audit.jsonl`, `calibration.json`, `claims.json`, `demo.log`, `evidence.json`, `media.json`, `pilot.lock.json`, `scores.json`, `similar-projects.json`, `summary.json`, `vectors.json`). |
| `archive/quality/` (3 files) | T1 | Frozen 30-project synthetic cohort (`quality.json`, `quality.jsonl` 2.10 MB, `quality.lock.json`). |
| `archive/diagnostics/` (4 files) | T1 | Frozen v1 5-vs-1 reproduction (`original-audit.jsonl`, `original-summary.json`, `original.lock.json`, `probe-run.json`). |
| `data/pilot_fixture/` (4 files) | T1 | Frozen synthetic pilot inputs (`deck.pdf`, `pitch.wav` 1.06 MB, `references.json`, `scenario.json`). |
| `docs/Kairos_Scoring_Review.pdf` | T3 | Single-page engineering review brief (135 KB, tracked). |

### Gitignored Local-Only Folders & Files (Excluded From GitHub)
- `models/` (8 files, **719.51 MB**) — pinned weights downloaded via `src/cli/fetch_models.py`.
- `runtime/` (878 files, **173.59 MB**) — vendored Windows packages (`attrs`, `av`, `ctranslate2`, `diskcache`, `faster_whisper`, `fastjsonschema`, `jsonschema`, `jsonschema_specifications`, `llama_cpp_python`, `nbclient`, `nbformat`, `referencing`, `rpds_py`, `tokenizers`).
- `runs/` (1,185 files, **107.15 MB**) — local outputs (`acceptance/`, `diagnosis/`, `evidence-review/`, `final-check/`, `final-live/`, `final-prepared/`, `final-verification/`, `review-verified/`, `verified/`, etc.).
- `inputs/`, `gold/` — reserved for confidential event entries and judge ballots.
- `files.sha256` — machine-local installation digest list (note: modifying Tier 3 docs requires regenerating local `files.sha256` if you want `.\Kairos.ps1 status` to pass locally).
- `Hackathon Evaluation Engine Plan.pdf` — private specification PDF.
- `Kairos_Scoring_Review.zip` — generated management package (publish as a GitHub Release asset).

---

## 8. Three-Tier Integrity & Audit-Chain Model

1. **Tier 1 (32 files — Cryptographically Frozen):** Locked byte-for-byte in `pilot.lock.json`, `quality.lock.json`, and `original.lock.json` (including CRLF inside `src/engine/rubric.py`, `src/engine/scorer.py`, and `archive/**`). `.gitattributes` sets `-text` so Windows/Linux checkouts preserve exact digests. Verified in CI on every push by `tools/check_repo.py`.
2. **Tier 2 (43 additional files, 53 total in snapshot):** Listed in gitignored `runs/final-verification/checksums.json["implementation"]`. Left byte-identical to tag `v0.1.0-pilot-baseline` so local review checks remain valid.
3. **Tier 3 (Mutable repo metadata, docs, templates, tools):** Safe to maintain freely; validated by `tools/check_repo.py`.

**Security caveat on chained logs:** SHA-256 chaining detects tampering *only* when checked against an independently retained trusted `head` digest. Anyone with write access to both `audit.jsonl` and `summary.json` could rewrite both — independent, write-once storage (T8.4) is mandatory for real events.

---

## 9. Operational End-to-End Workflows

1. **Prepare a real blind submission (after WS2 anonymization):** Place `deck.pdf`, recording, `references.json`, optional `README.md`, and filled copy of `templates/submission.json` inside gitignored `./inputs/001/`, then run:
   ```powershell
   .\Kairos.ps1 prepare -InputPath .\inputs\001 -OutputPath .\runs\001-prepared
   ```
   Review `media.json` (listen to audio), `claims.json`, `coverage.json` (unlinked spans), and `similar-projects.json`.
2. **Score operationally (`evidence-roles-v3`):**
   ```powershell
   .\Kairos.ps1 score -InputPath .\runs\001-prepared\blind-bundle.json -OutputPath .\runs\001-review
   ```
   Stop at any review hold (`eligible_score: null`). Never invent thresholds or transfer demos between teams.
3. **Human-review clearance:** Populate `templates/clearance-input.json` and run `.\Kairos.ps1 clear -InputPath .\runs\001-review -SpecPath .\inputs\001-clearance.json -OutputPath .\runs\001-cleared`.
4. **Live judging (T7.4):** Open `forms/Judge_Form.html`, lock independent pitch + delivery ratings with MM:SS timestamp & observation before comparing with reviewed AI pitch score, supply written reason if `gap > limit`, export JSON, and revalidate via `receive`.
5. **Calibration (T8.5):** Collect blind ballots via `forms/Calibration_Form.html` into gitignored `./gold/ballots/`, populate `templates/gold-matrix.json` with original pre-blend AI outputs (`judges` empty), then run `calibrate` and `compare` (keeping projects, judges, weights, and evidence fixed).
6. **Advisory blend (T8.3):** Populate `templates/event-input.json` with approved policy & 7 reviewed modules per team, then run `blend` or `live-blend`. Keep live `delivery` separate pending an approved weighting rule.

---

## 10. Offline Models, Runtime & Cross-Platform Rebuild

All 8 model weights are fetched and SHA-256 verified by `src/cli/fetch_models.py` from pinned Hugging Face revisions (no API key required):

| Asset Key | Hugging Face Repo | Pinned Commit | Local Path under `models/` | Size | SHA-256 (prefix) |
|---|---|---|---|---:|---|
| `qwen3` | `unsloth/Qwen3-0.6B-GGUF` | `50968a4468ef...` | `Qwen3-0.6B-Q4_0.gguf` | 364.45 MB | `33bcc57074ec...` |
| `smollm2` | `bartowski/SmolLM2-360M-Instruct-GGUF` | `7be6f65f1db7...` | `smol/SmolLM2-360M-Instruct-Q4_K_M.gguf` | 258.06 MB | `2fa3f013dcdd...` |
| `whisper/*` (4 files) | `SYSTRAN/faster-whisper-tiny` | `d90ca5fe2602...` | `whisper/{config.json,model.bin,tokenizer.json,vocabulary.txt}` | 74.58 MB | `dcb76c6586fc...` (`model.bin`) |
| `encoder/*` (2 files) | `sentence-transformers/all-MiniLM-L6-v2` | `1110a243fdf4...` | `encoder/{model_quint8_avx2.onnx,tokenizer.json}` | 22.42 MB | `b941bf19f1f1...` (`onnx`) |

Full SHA-256 strings live in `src/engine/pilot.py` (`MODEL_SHA`) and full commit SHAs live in `src/cli/fetch_models.py`. Total `models/` directory size on disk is **719.51 MB**.

**Prerequisites beyond `requirements.txt`:**
- Live inference: `requirements-live.txt` + `llama-cpp-python==0.3.18` CPU wheel.
- Full `acceptance-live` stack check & `tools/final_check.py` JS syntax check: **Node.js** (tested with v24.20.0).
- Full `tools/final_check.py` PDF/PNG rendering check: `requirements-audit.txt` (`pymupdf==2.0`) + Windows PowerShell.

---

## 11. Open Decisions & Event Release Gates

None of the following are assumed by code or documentation:
- **Policy:** Final 7 weights, normalization choice, missing-module rule, AI–judge blend ratio, raw judge `gap_limit`, cross-model `disagreement_limit`, live `delivery` weighting, track/rubric structure, L6 tolerance.
- **Scope:** Approval of the 3 local model families, language scope (currently English-only pilot), scanned-PDF OCR decision (no OCR currently performed), P1 T7.2 archive decision.
- **Sign-off:** Real T8.5/Q2 calibration report, bias audit sign-off, WS2/WS4/WS5/WS9 integration, 100-submission load test, week-later L6 rerun, judge training, independent audit retention, and tested manual fallback.

---

## 12. Troubleshooting & FAQ

- **Tests fail with `ModuleNotFoundError: No module named 'jsonschema'`:** Activate a `.venv` with `pip install -r requirements.txt` (or prepend `runtime/` on the full local install).
- **`.\Kairos.ps1 status` or `audit` says local manifest/inventory is missing:** Expected on a clean GitHub clone. Run `python -B tools/check_repo.py` and `.\Kairos.ps1 test` instead.
- **`invalid pdf header` printed during tests:** Expected stderr from the intentional corrupt-PDF negative test in `tests/test_engine.py`.
- **Both models agree yet `eligible_score` is `null`:** Expected safeguard when claims are unverified, evidence roles are missing, `disagreement_limit` is unset, or upstream flags remain open.
- **Blank slide text after `prepare`:** The extractor does not run OCR or video-frame analysis; inspect the slide manually.
- **Calibration returns `null` Spearman correlation:** Constant score vector or insufficient variance — cannot pass Q2.
- **Need an old pre-consolidation Markdown file?** Run `git show v0.1.0-pilot-baseline:<path>` (e.g., `docs/WS7_WS8.md`, `docs/Final_Check.md`, `docs/WS78_Automated_Review.md`, `docs/WS78_Previous_Review.md`).
