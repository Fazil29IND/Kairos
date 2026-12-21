# Kairos

WS7 and WS8 evidence-based scoring, local model evaluation and audit tooling.

[Quick start](HOW_TO_USE.md) | [GitHub setup](docs/GITHUB_SETUP.md) | [Contributing](CONTRIBUTING.md)

# Kairos — WS7 & WS8 Evaluation Engine

[Management ZIP](Kairos_Scoring_Review.zip) · [One-page brief](docs/Kairos_Scoring_Review.pdf) · [Final checks](docs/Final_Check.md) · [Runbook](docs/WS78_Runbook.md)

**Latest local verification** · [Findings and runbook](docs/WS78_Automated_Review.md) · [Executed live notebook](runs/final-verification/inputs/Live_Checks.ipynb) · [Verified results](runs/final-verification/WS78_Acceptance.ipynb)

The operational `score` and `real-cohort` commands use the revised evidence reader for idea and pitch. The original `live`, `verify` and `cohort` commands retain the frozen pilot for comparison. Run the new evidence and regression checks from PowerShell in this directory.

```powershell
.\Kairos.ps1 status
.\Kairos.ps1 test
.\Kairos.ps1 acceptance -InputPath .\runs\final-verification\inputs
.\Kairos.ps1 acceptance-live
```

The third command verifies the delivered live evidence and reruns local checks. The fourth starts a new complete synthetic WS7 and WS8 exercise, including fresh inference and two Jupyter notebooks. Keep the supplied run folders for both historical and revised measurements.

Local, evidence-first implementation of **WS7 (Idea & Pitch)** and **WS8 (Scoring, Normalization & Bias Controls)** from [Hackathon Evaluation Engine Plan.pdf](Hackathon%20Evaluation%20Engine%20Plan.pdf).

> **Status: `HOLD` — Event readiness pending organizer inputs & real calibration.**
> No weights, thresholds, model replacements, gold judge ballots, or peer workstream outputs are assumed or hardcoded. The archived pilot records remain immutable and verified under `archive/`.

---

## Project structure

The listing highlights the main files. The [delivery inventory](runs/final-check/inventory.json) lists every installed path except itself.

```text
C:\Kairos\
├── Kairos.ps1                         # Single Windows CLI launcher
├── README.md                          # Project overview, layout & quick start
├── requirements.txt                   # Replay / core Python dependencies
├── requirements-live.txt              # Live local inference dependencies
├── files.sha256                       # Workspace SHA-256 integrity manifest
├── Hackathon Evaluation Engine Plan.pdf
│
├── src/
│   ├── engine/                        # Frozen pilot core (9 files — byte-for-byte unchanged)
│   │   ├── aggregation.py             # Normalization (percentile), blending, Spearman, Q1/Q3–Q8 math
│   │   ├── content.py                 # Slide/audio extraction, embeddings, claims compare, tripwire
│   │   ├── controls.py                # Synthetic 30-project regression casebook
│   │   ├── evaluator.py               # Deterministic rubric mapping & strict validation
│   │   ├── event.py                   # Policy-gated calibrate/blend CLI
│   │   ├── pilot.py                   # Pinned model hashes, booking demo, Replay verifier
│   │   ├── reader.py                  # Dual-model logit role classifier
│   │   ├── rubric.py                  # Proposed 1–5 anchors (idea, pitch, delivery)
│   │   └── scorer.py                  # 2-model × 3-run harness, retries, freeze & Audit chain
│   │
│   ├── ws78/                          # Operational WS7/WS8 tooling (added post-pilot)
│   │   ├── evidence_roles.py          # Evidence reader for idea and pitch
│   │   ├── verification.py            # Equal-input checks and notebook verification
│   │   ├── handoff.py                 # Coverage, review queue, ballots and blending
│   │   ├── clearance.py               # Human-review clearance (review/advisory -> reviewed)
│   │   ├── cohort.py                  # Generalized Q1/Q3–Q6/Q8 cohort runner
│   │   ├── benchmarks.py              # Q7, I1–I3, L5, and L6 verification harnesses
│   │   └── manifest_agg.py            # T8.4 cross-workstream audit-manifest aggregator
│   │
│   └── cli/                           # Executable entry points
│       ├── acceptance.py              # Live and saved-input acceptance notebooks
│       ├── operations.py              # Evidence, review and ballot commands
│       ├── check_install.py           # Verifies archive, pilot engine, models & workspace manifest
│       ├── fetch_models.py            # Downloads & verifies pinned local models
│       ├── prepare_submission.py      # T7.2/T7.3 blind evidence bundle prep
│       ├── review_bundle.py           # T8.1 advisory scoring runner
│       ├── clear_review.py            # Human-review clearance CLI
│       ├── panel.py                   # T8.5 blind ballot importer, calibrator & comparator
│       ├── run_cohort.py              # Generalized real-cohort runner CLI
│       ├── run_checks.py              # Q7 / I1–I3 / L5 / L6 / manifest CLI
│       ├── validate_cohort.py         # Legacy 30-project synthetic runner (preserved)
│       ├── probe_original.py          # v1 5-vs-1 diagnostic reproduction tool
│       └── run_notebook.py            # Fresh-kernel notebook runner
│
├── forms/                             # Offline judge-facing HTML forms (T7.4 & T8.5)
│   ├── Judge_Form.html
│   └── Calibration_Form.html
│
├── templates/                         # Blank zero-assumption JSON templates & schema
│   ├── blind-bundle.json
│   ├── clearance-input.json
│   ├── cohort-spec.json
│   ├── event-input.json
│   ├── external-manifests.json
│   ├── gold-matrix.json
│   ├── injection-cases.json
│   ├── q7-cases.json
│   ├── score.schema.json
│   ├── submission.json
│   └── submission-example.json
│
├── notebooks/                         # Pilot & synthetic validation notebooks
│   ├── WS78_Live_Checks.ipynb
│   ├── WS78_Acceptance.ipynb
│   ├── WS7_WS8.ipynb
│   └── Validation.ipynb
│
├── tools/final_check.py               # Read-only installation audit
├── tests/                             # Automated unittest suite
├── docs/                              # Technical report, workflow & concepts
│   ├── Final_Check.md
│   ├── WS78_Automated_Review.md
│   ├── WS78_Runbook.md
│   ├── WS7_WS8.md
│   ├── Workflow.md
│   ├── Project_Explanation.md
│   └── Scoring_Concepts.md
│
├── data/pilot_fixture/                # Original synthetic pilot inputs (immutable)
├── archive/                           # Immutable historical records (pilot v2, cohort, diagnostics)
├── models/                            # Pinned local weights (offline)
├── runtime/                           # Offline supplementary Python packages
└── runs/                              # Local evidence and new run directories
```

---

## Common Commands

```powershell
Set-Location -LiteralPath 'C:\Kairos'

# Verify archive integrity, model hashes, and workspace manifest
.\Kairos.ps1 status

# Check every delivered file, folder and audit chain
.\Kairos.ps1 audit

# Run the automated test suite
.\Kairos.ps1 test

# Replay main notebook in a fresh kernel against archived pilot responses
.\Kairos.ps1 verify

# Run deterministic L5 bad-input verification suite
.\Kairos.ps1 l5

# The remaining examples require the named input files and new output paths.
# Prepare and score a blind submission with WS2 anonymization and WS4 links.
.\Kairos.ps1 prepare -InputPath .\inputs\001 -OutputPath .\runs\001-prepared
.\Kairos.ps1 score   -InputPath .\runs\001-prepared\blind-bundle.json -OutputPath .\runs\001-review

# Record explicit human-review clearance (bridges scorer.py -> event.py)
.\Kairos.ps1 clear -InputPath .\runs\001-review -SpecPath .\inputs\001-clearance.json -OutputPath .\runs\001-cleared

# Run generalized Q1 / Q3-Q6 / Q8 cohort runner on supplied blind bundles
.\Kairos.ps1 real-cohort -InputPath .\inputs\cohort-spec.json -OutputPath .\runs\cohort-out

# Run Q7 claims, I1-I3 injection, L6 live rerun, and T8.4 manifest aggregation
.\Kairos.ps1 q7        -InputPath .\inputs\q7-cases.json -OutputPath .\runs\q7-out
.\Kairos.ps1 injection -InputPath .\inputs\injection-cases.json -OutputPath .\runs\inj-out
.\Kairos.ps1 l6        -InputPath .\archive\reports -SpecPath .\templates\blind-bundle.json -OutputPath .\runs\l6-out -Tolerance 0
.\Kairos.ps1 manifest  -InputPath .\inputs\external-manifests.json -OutputPath .\runs\release-manifest.json

# T8.5 calibration, candidate comparison, and T8.3 advisory blend
.\Kairos.ps1 calibrate -InputPath .\gold\matrix.json -Ballots .\gold\ballots -OutputPath .\runs\cal-baseline.json
.\Kairos.ps1 compare   -InputPath .\runs\cal-baseline.json -Ballots .\runs\cal-candidate.json -OutputPath .\runs\cal-diff.json
.\Kairos.ps1 blend     -InputPath .\inputs\cohort.json -OutputPath .\runs\event-advisory.json
```

---

## What remains before official judging

1. **Policy & weights:** Final 7 weights, normalization choice (percentile vs. z-score), missing-module rule, AI–judge blend ratio, raw `gap_limit`, `disagreement_limit`, live `delivery` weighting, track/rubric structure.
2. **Models & scope:** Approval of local `Qwen3-0.6B` / `SmolLM2-360M-Instruct` / `Whisper tiny` (or replacement), language scope, scanned-PDF OCR decision, P1 T7.2 archive decision.
3. **Upstream/downstream workstreams:** WS2 anonymization, WS4 claim extraction & observations (plus peer scoring modules T4.3/T4.4/T5.3/T6.4/T6.5), WS5 authoritative injection scanner, WS9 auth/RBAC/persistence/appeals UI, queue/worker orchestration.
4. **Calibration & go/no-go:** 10 real frozen gold projects × 3–5 blind judge ballots (T8.5 / Q2), full Q1–Q8 / I1–I3 / L1–L6 / U1–U4 sign-off, and independent tamper-resistant audit storage (T8.4).
