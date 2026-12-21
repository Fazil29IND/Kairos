# Kairos workflow

[Final checks and release conditions](Final_Check.md) · **Current operational path** · [Two-notebook runbook, verification and commands](WS78_Runbook.md). The live and replay examples below reproduce the original pilot. Use `acceptance-live` for the revised idea and pitch reader, matched edits and automated checks.

**Operator guide · WS7 and WS8**  
[Project and findings](Project_Explanation.md) · [Scoring concepts](Scoring_Concepts.md) · [Technical report](WS7_WS8.md)

Use sections 1–2 to demonstrate the installed pilot. Sections 3–6 describe how to process real entries once the organizer supplies approved inputs. A completed notebook proves that the workflow ran. Only a reviewed, eligible score can advance to event aggregation.

## 1. Check the installation

Open PowerShell on the installed computer. Run each command separately and stop if it reports a failure.

```powershell
Set-Location -LiteralPath 'C:\Kairos'
.\Kairos.ps1 status
.\Kairos.ps1 test
.\Kairos.ps1 verify
```

| Command | What to look for |
|---|---|
| `status` | Package integrity, local model availability and saved audit checks. Investigate unexpected changes before scoring. |
| `test` | The current suite has 86 tests. The [test log](../runs/final-verification/tests.log) lists each result. |
| `audit` | Check all local files and folders against the delivery inventory, validate the notebooks and audit chains, and compare the management ZIP with the executed results. |
| `verify` | A new Jupyter kernel executes [the main notebook](../notebooks/WS7_WS8.ipynb) against saved model responses. This checks reproducibility without starting fresh inference. |

The [launcher](../Kairos.ps1) configures the project’s local Python packages, offline models and Jupyter directories for the command. It restores the previous environment afterward. Keep `archive/reports` and `archive/quality` intact. New runs belong in `runs`.

## 2. Demonstrate the project

Choose the run that answers your question. Each line below is independent.

```powershell
.\Kairos.ps1 live
.\Kairos.ps1 score -InputPath .\templates\blind-bundle.json -OutputPath .\runs\sample-review
.\Kairos.ps1 probe
.\Kairos.ps1 cohort
```

- **Live** executes the pilot notebook with fresh local inference. Compare the resulting claim decisions, citations and model scores with the [saved summary](../archive/reports/summary.json).
- **Score** starts with an already prepared synthetic bundle. Open `runs\sample-review\summary.json` first. Follow the evidence trail in `scores.json`, `claims.json` and `audit.jsonl`. Retain `review.lock.json` with them.
- **Probe** reproduces the old scoring problem under three controlled input conditions. Use this for diagnosis only.
- **Cohort** runs the synthetic validation set. See [the validation notebook](../notebooks/Validation.ipynb) and [recorded metrics](../archive/quality/quality.json) for interpretation.

For a repeat, choose a fresh explicit output name, such as `sample-review-02`. The original pilot produced a median of 3 for both idea and pitch. The case remained under review. A blank eligible score is the expected safeguard when a hold applies.

## 3. Prepare one real submission

The following paths illustrate a future entry. Create them from reviewed event data. The project does not include real Team #001 evidence.

| File in `inputs\001` | Responsible person and purpose |
|---|---|
| `submission.json` | A trusted operator fills in the [blank template](../templates/submission.json). Use the [synthetic example](../templates/submission-example.json) for field layout only. |
| `deck.pdf` and recording | WS2 supplies frozen, anonymized media. The recording filename must match the metadata. |
| `README.md` | Optional anonymized explanation of the idea. |
| `references.json` | A reviewer freezes summaries from past hackathons and public repositories. Follow the [reference format](../data/pilot_fixture/references.json). |

1. Verify the blind team ID, language, summary, anonymization and upstream flags. Set `anonymization_verified` only after the actual check. Process untrusted files in the event’s isolated environment.
2. Give each independent demonstration, code finding or test a unique ID, kind, location and observation text. Keep participant assertions separate.
3. Run preparation and inspect the generated files.

```powershell
.\Kairos.ps1 prepare -InputPath .\inputs\001 -OutputPath .\runs\001-prepared
```

| Output | Review before continuing |
|---|---|
| `media.json` | Listen at the listed timestamps and compare slide lines with the PDF. Check numbers, negatives, names and omitted pages. |
| `claims.json` | Match every material WS4 claim to an exact quote and its check IDs. Record support, contradiction or an inconclusive result. |
| `similar-projects.json` | Read the closest projects and identify specific similarities and differences. |
| `blind-bundle.json` | Check the evidence selected for scoring, verified findings and unresolved flags. |
| `input-digests.json` | Retain the fingerprints of the inputs used in this preparation. |

If extraction was needed to obtain quote IDs, complete the claim links in the input metadata and prepare again in a fresh directory. Score the reviewed version. Preserve the original and record corrections. A missing check stays unverified. Resolve `claims_not_checked` only after independent review.

## 4. Score and inspect

```powershell
.\Kairos.ps1 score -InputPath .\runs\001-prepared\blind-bundle.json -OutputPath .\runs\001-review
```

Check both areas separately. For each, inspect three runs from each model, each model’s median, their gap, the selected passages and the independent observations. Read the justification against the cited text. A valid ID alone cannot establish that an observation supports a claim.

**Stop at any review hold.** Preserve raw findings for the reviewer. Keep `eligible_score` empty until the issue is resolved under event policy. Never invent a threshold, substitute a zero, or transfer a demo result from another team.

## 5. Collect human judgments and calibrate

The two forms serve different purposes.

- **Live presentation** — Open [Judge Form](../forms/Judge_Form.html). Enter the blind team and judge IDs, score pitch content and delivery separately, and record an observed behavior with an MM:SS timestamp. Lock the independent rating before revealing the approved AI value. Explain gaps above the approved limit. Export the record and have the receiving application revalidate it with `validate_live` using trusted values.
- **Calibration** — Use [Calibration Form](../forms/Calibration_Form.html) without revealing AI scores. Obtain a complete ballot with seven ratings and evidence notes from each of 3–5 independent judges for each of ten frozen projects. Store exports in protected storage. The HTML forms provide no account system or central storage.

Populate [the gold matrix](../templates/gold-matrix.json) with approved weights, evidence and reviewed original AI outputs. Leave `judges` empty for ballot import. The commands below require those real files. Run the first command before tuning. Run the remaining two only after generating a candidate matrix with one documented change.

```powershell
.\Kairos.ps1 calibrate -InputPath .\gold\matrix.json -Ballots .\gold\ballots -OutputPath .\runs\baseline.json
.\Kairos.ps1 calibrate -InputPath .\gold\candidate-matrix.json -Ballots .\gold\ballots -OutputPath .\runs\candidate.json
.\Kairos.ps1 compare -InputPath .\runs\baseline.json -Ballots .\runs\candidate.json -OutputPath .\runs\change.json
```

For `compare`, `-Ballots` takes the second **report file**. Keep judges, projects, evidence and weights fixed. Examine individual errors and area correlations as well as the overall result. Record any tuning-set reuse. Obtain human sign-off before event use.

## 6. Produce an advisory result

Start with [the event template](../templates/event-input.json). Supply the approved roster, seven reviewed module scores per team, judge ratings, weights, AI share and gap policy. Include each required judge and area explanation. Keep live delivery separate pending an approved weighting rule.

```powershell
.\Kairos.ps1 blend -InputPath .\inputs\cohort.json -OutputPath .\runs\advisory.json
```

Check the roster, tied ranks, module contributions and explanations before handing the advisory result to the judging panel. Retain inputs, manifests, logs, decisions and signed approval together. Preserve an independent trusted copy of the audit head.

## Troubleshooting

| Symptom | Next action |
|---|---|
| Replay works but live inference fails | Run `status` and inspect model and runtime checks. Replay uses saved responses. |
| A slide has no extracted text | Check the original page manually. The extractor performs no OCR or video-frame interpretation. |
| Both models agree but the case is held | Inspect unsupported claims, missing roles, evidence quality and pending policy values. |
| Calibration reports an undefined correlation | Check for constant scores and insufficient variation. Leave the result unresolved. |
| Aggregation stops | Inspect missing modules, duplicate IDs, incomplete reasons and unapproved settings. Preserve the fixed roster. |

