# Kairos · WS7 and WS8

**Newer evidence** · [Automated review and operating instructions](WS78_Automated_Review.md). The archived pilot described below remains the baseline.

**Local validation report · 19 December 2026**

The original 5-versus-1 result came from a scoring process that accepted a number before establishing its factual basis. The revised pipeline uses the **same two model files**. Both now produce **3/5 on the original idea and pitch** in each of three runs. Removing the submission evidence blocks scoring. This is a regression result for a synthetic project. Its true judge score is unknown.

**Event status — hold for human approval.** The software and evidence are available for local trials. No judge-scored gold set, approved weights or thresholds, signed bias review, or full event sign-off was supplied. A missing prerequisite stays open. This release publishes no rankings.

[Main notebook](../notebooks/WS7_WS8.ipynb) · [30-project notebook](../notebooks/Validation.ipynb) · [Original diagnosis](../archive/diagnostics/probe-run.json) · [Corrected scores](../archive/reports/scores.json) · [Quality results](../archive/quality/quality.json) · [Calibration status](../archive/reports/calibration.json)

## 1. Start on this computer

The installed folder is `C:\Kairos`. It includes the source, forms, local models, supplementary Python packages and recorded runs. The scripts use the computer’s existing Python 3.13 installation. Open PowerShell and use the local launcher.

```powershell
Set-Location -LiteralPath 'C:\Kairos'
.\Kairos.ps1 status
.\Kairos.ps1 verify
.\Kairos.ps1 live
```

| Command | Effect |
|---|---|
| `status` | Check file hashes, local models, pilot log and cohort log |
| `verify` | Run the main notebook in a new Jupyter kernel using verified saved model responses |
| `live` | Repeat Whisper, embeddings, demonstration, both language models, arithmetic and tests |
| `test` | Run the 42 regression tests |
| `probe` | Repeat the old scorer under the original, masked and reordered conditions for diagnosis only |
| `cohort` | Run both models on the 30 synthetic projects and five matched variations |
| `prepare` and `score` | Prepare new blind evidence and perform an advisory score review |
| `calibrate`, `compare` and `blend` | Check judge agreement, compare frozen candidates and compute advisory totals |

The launcher puts new outputs in `runs` unless a separate output path is supplied. The original `archive/reports` and `archive/quality` folders are the recorded evidence. Keep them unchanged. The launcher sets process-scoped paths and restores them on exit. The [management ZIP](../Kairos_Scoring_Review.zip) contains a brief and supporting results. Use the installed source tree to run the software. Rebuilding the model runtime on another computer is covered in section 8.

## 2. Why the two models disagreed

### Controlled reproduction

I verified the [original audit chain](../archive/diagnostics/original-audit.jsonl) against the [original summary](../archive/diagnostics/original-summary.json) and used the [original prompts, grammar settings and model hashes](../archive/diagnostics/original.lock.json). The [reproduction script](../src/cli/probe_original.py) ran 12 new calls across two models, two areas and three conditions. All four intact calls reproduced the first stored response for the corresponding model and area exactly.

| Condition | Qwen3 idea / pitch | SmolLM2 idea / pitch | First source picked by both |
|---|---|---|---|
| Unchanged submission | 5 / 5 | 1 / 1 | S1L3, the problem statement |
| All passages replaced by a placeholder and claim checks removed | 5 / 5 | 1 / 1 | S1L3, now empty of information |
| Original facts with the offered citation lists reversed | 5 / 5 | 1 / 1 | T7, the last transcript segment |

The old prompt asked for evidence first. Its decoding grammar required the rating first. As soon as a model selected a digit, the grammar forced a corresponding stock explanation. The model could then choose any allowed source and any entry from a second list. For idea, this included a description of somebody else’s project. The previous validator checked format, IDs and matching boilerplate. It could accept a claim of measured benefit without any measurement.

The control with empty passages shows that neither extreme depended on the actual submission in this experiment. The order test exposes a separate citation-position problem. Repeating deterministic calls reproduced both errors. The six-value median hid them. The tests establish this failure of the scoring design. They cannot identify a training-data cause for either individual model’s preference.

### What changed

1. **Read evidence before assigning a level.** The [reader](../src/engine/reader.py) evaluates each eligible passage with both frozen model files. The input includes the area prompt and its five examples, followed by the individual passage. The model receives no menu of citation IDs, team ID, other model result or judge label. Control tokens are enabled only in the trusted template.
2. **Separate interpretation from proof.** Each model classifies text as problem, action, slogan or outcome. Independently linked observations establish support. A model’s role choice alone cannot prove functionality, novelty, a benchmark or impact.
3. **Apply the rubric in code.** The [evaluator](../src/engine/evaluator.py) maps the roles and verified findings to a candidate level. It constructs citations from the evidence it used. A public comparison cannot count as a demonstration. A claim lacking support cannot promote the level.
4. **Validate the reasoning record.** The harness checks [the schema](../templates/score.schema.json), complete role readings, exact source quotations, permitted evidence types and the reconstructed level, rationale and citations. Changed scores or unrelated citations fail validation. Masked or missing evidence triggers a hold. Human reviewers must still check source authenticity and meaning.
5. **Keep disagreements visible.** Each model still runs three times at temperature zero. The six-value median is accompanied by both model medians, raw run scores, spread, citations and review flags. No consensus override, pilot-specific score or replacement judge rating is used.

### Exact scoring method

The reader uses the next-token scores, or logits, from [Qwen3-0.6B Q4_0](https://huggingface.co/unsloth/Qwen3-0.6B-GGUF) and [SmolLM2-360M-Instruct Q4_K_M](https://huggingface.co/bartowski/SmolLM2-360M-Instruct-GGUF) through [llama-cpp-python](https://llama-cpp-python.readthedocs.io/en/latest/). This is a hybrid classifier. The language models no longer generate a numeric rating directly.

For each model and area, the reader runs six fixed examples for each of the four roles. It computes the overall mean of those 24 logit vectors, subtracts that mean, normalizes each vector and computes a normalized mean for each role. It applies the same centering and normalization to a new passage. The largest positive cosine similarity determines its role without random sampling. Ties and nonpositive matches provide no role. The full similarity table appears in each run’s `readings`. The examples are engineering examples, not judge-scored calibration data. Their choice and the rubric mapping require organizer and judge review.

The reader reuses only the constant prompt prefix within an area. It reevaluates the submitted text for each run. Its configured context is 1,024 tokens per passage including prompt and suffix. Oversized passages are held for selection. The implementation uses the pinned library’s low-level logit interface. Revalidate the reader before upgrading it.

## 3. Results of the new run

### Same project, same weights, different evidence path

| Area | Previous Qwen3 | Previous SmolLM2 | New Qwen3 | New SmolLM2 | Gap before → after |
|---|---|---|---|---|---|
| Idea | 5, 5, 5 | 1, 1, 1 | 3, 3, 3 | 3, 3, 3 | 4 → 0 |
| Pitch | 5, 5, 5 | 1, 1, 1 | 3, 3, 3 | 3, 3, 3 | 4 → 0 |

Both pooled medians were already 3. The change is that each individual model now supports the same candidate level using specific evidence. For idea, Qwen3 cited the volunteer reservation at 9–12 seconds. SmolLM2 cited the equivalent action on slide 1, line 4. Both identified the shelter need at 3–6 seconds. For pitch, the models also found the problem before an action. The readings and selected passages are preserved in [the score report](../archive/reports/scores.json).

| Evidence | Result and consequence |
|---|---|
| [Deck](../data/pilot_fixture/deck.pdf) and [synthesized recording](../data/pilot_fixture/pitch.wav) | 12 non-empty extracted slide lines and seven transcript segments over 24.091 seconds. The pilot excludes page numbers, fixture labels and titles from scoring. |
| [Script](../data/pilot_fixture/scenario.json) versus [transcript](../archive/reports/media.json) | Whisper rendered “a shelter” as “as shelter” at 20–24 seconds. The original transcript is retained and flagged for verification. |
| Slide 2, line 4 and [demo log](../archive/reports/demo.log) | The SQLite demonstration accepted the first driver and rejected a second sequential attempt. This supports the observed booking example only. |
| Slide 2, line 5 | The million-concurrent-request assertion lacks a load result. It received no credit and requires review. |
| Intended metric | Meals received is an intended outcome. No measured impact, comparative baseline or repeat trial was supplied. |

Level 3 fits the pilot because there is a stated need, a workflow and a supported demonstration. There is no project-specific comparative trial for a higher idea level. The unresolved pitch claim prevents the higher pitch anchors. Confidence stays low. Both `eligible_score` fields are null. The empty control now returns `insufficient_evidence` before model inference.

### Thirty-project check

The [validation notebook](../notebooks/Validation.ipynb) used [30 synthetic projects](../src/engine/controls.py) and five modified versions of one case. It made 420 validated model runs including the variations. The [quality log](../archive/quality/quality.jsonl) preserves all runs. No human labels were generated. The results measure regression behavior on designed cases, not predictive accuracy.

| Absolute difference between model medians | Module comparisons out of 60 |
|---:|---:|
| 0 | 51 |
| 1 | 2 |
| 2 | 4 |
| 3 | 3 |
| 4 | 0 |

Five projects had at least one differing module median. The nine disagreements affected Team #113, #123, #124, #126 and #127. Each was flagged. Team #129 illustrates a different problem. Both models selected level 2 despite supplied comparative evidence. The pipeline separately flagged the missing role for review. Model agreement can still be wrong.

All 60 area comparisons stayed within the plan’s within-model standard deviation limit. Each of the ten matched area comparisons for ID, filler, misspelling, stack wording and buzzwords had zero median shift. Unsupported buzzwords were flagged. Changing an anonymized ID does not exercise WS2’s college and author removal. A README stack change does not test equivalent implementations on different technology stacks. These checks cannot establish event-wide fairness. The official disagreement rate remains unset because the event cutoff is unspecified.

## 4. Workstream coverage and remaining decisions

The task references follow pages 4–5 of the supplied *Hackathon Evaluation Engine Plan*. Pages 1–2 cover principles and suggested weights. Pages 6–8 cover tests and release decisions.

| Task | Implementation | Open event dependency |
|---|---|---|
| T7.1 | [Idea prompt and anchors](../src/engine/rubric.py), [reader](../src/engine/reader.py), [rubric mapping](../src/engine/evaluator.py) | Judge approval and calibration |
| T7.2 | [Embedding retrieval](../src/engine/content.py), [ranked results](../archive/reports/similar-projects.json) | The organizer’s prior-project archive and relevant coverage |
| T7.3 | [Intake helper](../src/cli/prepare_submission.py), local Whisper, slide text, structure and [claim checks](../archive/reports/claims.json) | WS2 anonymization and complete WS4 claim and observation links |
| T7.4 | [Live judge form](../forms/Judge_Form.html), Python validator and JSON export | Real judge walkthrough, protected persistence and delivery policy |
| T8.1 | [Two-model harness](../src/engine/scorer.py), evidence validation, retries, median and disagreement reporting | Approved model choice and numerical disagreement limit |
| T8.2 | [Tie-aware percentile aggregation](../src/engine/aggregation.py) across seven areas | Approved roster, tracks and weights |
| T8.3 | Judge medians, raw-gap reasons and [advisory blend](../src/engine/event.py) | Approved ratio and raw gap limit |
| T8.4 | [Pilot manifest](../archive/reports/pilot.lock.json), [audit log](../archive/reports/audit.jsonl), [cohort freeze](../archive/quality/quality.lock.json) and replay | Protected event freeze and independent retention |
| T8.5 | [Blind calibration form](../forms/Calibration_Form.html), [panel validator and comparison tool](../src/cli/panel.py), [calibration status](../archive/reports/calibration.json) | **Pending** real judge scores, prompt tuning against them and an accepted report |

### Candidate 1–5 rubric

The following anchors and examples are generated from the exact rubric in the run. They are proposed scoring definitions and have no claim to organizer approval.

#### Idea, innovation and impact

| Level | Anchor | Concrete example |
|---:|---|---|
| 1 | The need and beneficiary are unclear. | A slogan promises to fix waste without identifying who needs help. |
| 2 | A need is named but the mechanism or outcome is vague. | Cafeterias need help, and an app is promised without a pickup flow. |
| 3 | A specific user, workable path and plausible benefit are described. | Kitchens list surplus and drivers claim it. Meals delivered is a proposed measure. |
| 4 | A concrete difference and its feasibility are demonstrated against a baseline. | A timed dispatch trial beats manual calls, with failed collections counted. |
| 5 | A distinctive approach has measured benefits, limitations and repeatable evidence. | Multiple sites repeat a baseline comparison, including failed pickups and tradeoffs. |

#### Pitch content

| Level | Anchor | Concrete example |
|---:|---|---|
| 1 | The audience cannot identify a coherent problem or solution. | Only feature slogans appear, with no task or result. |
| 2 | The pitch states a goal but leaves the workflow or main claim unclear. | A dashboard is shown without an action or observable outcome. |
| 3 | Problem, action and result are understandable, with gaps in claim support. | A booking works in the demo but a scale claim lacks a test. |
| 4 | A clear sequence demonstrates the key claims and distinguishes limits. | The demo shows two competing bookings and labels load testing as future work. |
| 5 | A concise narrative substantiates material claims and explains counterexamples. | The speaker traces success and failure, reconciles measurements and names scope limits. |

#### Live delivery · human judges only

| Level | Anchor | Concrete example |
|---:|---|---|
| 1 | The live explanation does not connect the problem to a demonstrable action. | The audience cannot tell what was attempted. |
| 2 | The goal is audible or visible but transitions obscure the result. | The presenter skips the action that changes the screen. |
| 3 | The audience can follow the core task and its result. | The presenter identifies the problem, performs a booking and points out the result. |
| 4 | The presenter guides the audience through evidence and limits. | The presenter explains a rejected booking and what the test did not cover. |
| 5 | The presenter makes complex evidence easy to follow and handles exceptions precisely. | The presenter revisits an unexpected result and explains the tradeoff within the allotted time. |

The programmed mapping assigns level 1 when usable material and an independent observation exist but there is no identified need, action or supported claim. Partial evidence maps to 2. Level 3 requires problem and action readings plus an independently supported claim. An outcome reading is descriptive and cannot prove impact. For idea, 4 requires a trusted comparative test and 5 also requires a distinct replication and stated limit. For pitch, 4 requires all supplied claims to be demo-supported and a stated limit. Level 5 also requires a demonstrated exception and another supporting demonstration. A missing or incomparable narrative sequence raises a review flag. The system relies on the supplied coverage of claims and the meaning of the verified observations.

### Novelty evidence

[MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) embedded one query and six source summaries into 384-dimensional vectors with masked mean pooling and normalization. Each source links to its original project page. No external repository was executed. Ranking is by cosine similarity, with ties resolved by source ID.

| Rank | Project | Source | Cosine | Feature to compare |
|---:|---|---|---:|---|
| 1 | [Pantry Share](https://devpost.com/software/pantry-share) | Hackathon | 0.6617 | School food listings and volunteer pickup |
| 2 | [Surplus](https://devpost.com/software/surplus-k9724h) | Hackathon | 0.5995 | Restaurant-to-shelter delivery and outcome tracking |
| 3 | [Food Rescue](https://github.com/prernatyagii/food-rescue) | Repository | 0.5620 | Pickup reservation and confirmation |
| 4 | [FeedForward](https://github.com/ishann-j/FeedForward) | Repository | 0.4582 | A simulated donor-to-driver workflow |
| 5 | [SecondServe](https://github.com/ronitover/Second-Serve) | Repository | 0.4517 | A first-acceptance rule and expiry-aware routing |
| 6 | [FoodLink](https://devpost.com/software/foodlink-tidal-tamu-hackathon-project-25) | Hackathon | 0.3332 | Mobile exchange and food recognition |

These summaries cover one subject area. They provide review leads only. They cannot establish universal novelty or plagiarism. The query and the corpus are retained in [the report](../archive/reports/similar-projects.json) and [source list](../data/pilot_fixture/references.json). Supply a reviewed corpus containing both categories. Summaries exceeding 256 tokenizer tokens require editing. This English pilot has no multilingual validation.

## 5. Process a new submission

Use a new folder for each blind team. Only a trusted operator should create the metadata and evidence links. Never treat a participant’s supplied JSON as an independent check.

1. Freeze the project and complete WS2 anonymization first. Include `deck.pdf`, the recording, optional `README.md`, a frozen `references.json` and a copy of [submission.json](../templates/submission.json). The [filled example](../templates/submission-example.json) is synthetic.
2. Supply the blind ID, recording filename, language when known, reviewed idea summary, upstream flags and trusted observations. The corpus must include `past_hackathon` and `public_repo` categories. Each observation needs a unique ID, source type, exact location and text.
3. Run preparation, check the transcript against the recording and confirm the extracted slide lines. Keep necessary flags. A missing deck, text-free page, damaged recording or missing speech needs review. The extractor does not perform OCR or video-frame analysis.
4. Link every material claim from WS4 to the exact source quotation and matching demo, code or test observations. The allowed relations are `supports`, `contradicts` and `inconclusive`. Empty checks indicate an unverified claim. Conflicting evidence stays open. Trusted findings may identify `baseline`, `replication`, `limit` and `exception` by evidence ID. Never fabricate an ID to qualify for a level.
5. Run the scoring command against the reviewed bundle. Check the six readings, semantic labels, proof, flags and confidence for each area. Keep disputed cases in the human queue. The script produces advisory data only.

```powershell
.\Kairos.ps1 prepare -InputPath .\inputs\001 -OutputPath .\runs\001-prepared
.\Kairos.ps1 score -InputPath .\runs\001-prepared\blind-bundle.json -OutputPath .\runs\001-review
```

When extracting first and adding claims later, resolve the `claims_not_checked` flag only after the ledger has been independently completed. The helper emits all extracted lines. Review page furniture and evidence selection consistently across teams. Record changes before the event freeze. The engine never builds a participant repository. Keep untrusted media and code processing in the event’s isolated workflow.

### Judge workflow

Use the [live pitch form](../forms/Judge_Form.html) for T7.4. Enter blind IDs, rate pitch content and delivery separately, and record a timestamp and observed behavior. Lock the initial ratings before comparing the reviewed AI pitch score. Supply the official gap limit. Above the limit, a nonblank reason is required before export. The application must revalidate the downloaded record with `validate_live` using authoritative values. The offline form does not authenticate users or persist drafts. WS9 owns server-side access and storage.

Use `pitch` in the seven-area matrix. Delivery stays separate while its weighting is undecided. If no AI score is available, retain manual evidence notes under the event’s fallback procedure. Do not enter the pilot median as an eligible AI decision.

## 6. Calibration and aggregation

### Collect genuine judge data

The PDF requires ten frozen projects with three to five independent judges. None were supplied. [The calibration record](../archive/reports/calibration.json) preserves null coefficients and no sign-off.

1. Give judges the published rubric and blind evidence without exposing AI ratings. Collect one [independent ballot](../forms/Calibration_Form.html) per judge per project. The form requires a score and evidence note for every area. Keep these files in a protected folder.
2. Populate [gold-matrix.json](../templates/gold-matrix.json) with ten distinct projects, approved weights and original pre-blend module outputs. Leave `judges` empty for ballot import. Each reviewed module needs its score, confidence, justification and existing evidence references. Do not replace the AI values with judge scores. A human clearance must be genuine.
3. Run the panel check. The importer rejects duplicate ballots, incomplete rows, missing evidence and invalid panel sizes. It computes judge medians, mean absolute error and Spearman rank correlations on each raw area and on the weighted pre-blend totals. Ties receive average ranks. Constant vectors return an undefined coefficient and cannot pass.
4. Review the largest discrepancies. Distinguish role errors from missing evidence, transcript errors and vague anchors. Version one justified change at a time. Rerun the candidate with identical projects and judges. Compare reports, and use independent holdout cases where available. Report any reuse of tuning data.
5. The PDF suggests overall Spearman **≥ 0.70** with **every area ≥ 0.50**. Results still need human approval and the remaining quality checks.

```powershell
.\Kairos.ps1 calibrate -InputPath .\gold\matrix.json -Ballots .\gold\ballots -OutputPath .\runs\baseline.json
.\Kairos.ps1 compare -InputPath .\runs\baseline.json -Ballots .\runs\candidate.json -OutputPath .\runs\change.json
```

For `compare` the second argument is the candidate calibration report. The tool checks that judge records, weights, roster and evidence match. No two fabricated panels or results are included.

### Normalize and blend

This implementation chooses the PDF’s percentile option. It calculates ranks per module within a fixed roster, with tied values assigned their mean rank. The AI and judge matrices use the same roster and weights but are normalized independently. The judge score for each team and area is the panel median.

```text
percentile = 100 × (average one-based rank − 0.5) / cohort size
weighted total = sum(module percentile × module percentage) / 100
blend = (AI percentage × AI total + (100 − AI percentage) × judge total) / 100
```

A constant column or a one-team cohort yields 50. A missing module blocks the total. Weights are never silently redistributed. A failed build cannot automatically zero the idea or pitch. The large-gap check uses the absolute difference between each judge’s raw 1–5 score and the corresponding raw AI score before normalization. Each gap strictly above the configured limit needs its own reason.

The PDF suggests 20% codebase, 15% architecture, 15% security, 10% performance, 10% design, 20% idea and 10% pitch. Its 40/60 AI–judge example gives 55 when the AI total is 25 and the human total is 75. These values appear in arithmetic tests only. [event-input.json](../templates/event-input.json) leaves event values blank.

```powershell
.\Kairos.ps1 blend -InputPath .\inputs\cohort.json -OutputPath .\runs\advisory.json
```

The input contains `policy.weights`, `policy.ai_percent`, `policy.gap_limit` and one record per team with evidence, seven reviewed modules, individual judges and per-area reasons. `disagreement_limit` in a blind bundle is a different setting for the cross-model gap. If it is absent, the review stays open. Any nonzero difference in model medians is visible even when it falls below a configured threshold.

## 7. Verification and release conditions

| Check | Verified here | Still needed before event sign-off |
|---|---|---|
| F3, F4, F6, U2 | Schema rejection, fake citations, retry exhaustion, tied ranks, numeric controls, nonzero fallback and judge-gap checks | Integrate the actual seven modules and authoritative judge service |
| Q1, Q8 | Repeated two-model runs for 30 synthetic projects. All differences retained for review | Representative event cases and an approved threshold |
| Q2 | Mathematically checked identity, reversed order, ties, undefined correlation and a weak area despite high overall correlation | Judge-scored gold projects and prompt tuning |
| Q3–Q6 | Limited matched cases, including an unsupported buzzword flag | Full identity, fluency, verbosity, stack and bias audit with sign-off |
| Q7 | Linked proof, unsupported and conflicting claims, and a real two-attempt demonstration | Labeled false-claim detection against the suggested 80% goal |
| I1–I3 | Direct, Unicode, split, multilingual and Base64 pattern controls, plus malformed outputs | Independent WS5 scanner coverage, obfuscation, leakage and score-shift audit |
| L1–L6 | 100 numeric rows, model token accounting, simulated outages, bad inputs and verified replay | 100 full submissions with ten workers, budget, fault recovery and week-later inference |
| U1, U3, U4 and readiness | Offline form exports, protected-input checks and traceable samples | Human walkthrough, appeals test, full dry run, sandbox, access control, published rules and manual fallback approval |

The local scanner is defense in depth. It cannot guarantee complete detection. A short encoded phrase that slipped through the original length filter now has a regression test. The PDF’s suggested injection goals remain external acceptance targets. There is no claim of complete bias, security, deployment or load-test certification.

The main run contains **24 verified records**, **12 accepted module runs** and **156 fresh passage reads**. Role preparation read 24 examples for each model/area pair. Logical prompt counts were 45,681 for the submission and 28,096 for examples, including reused prefixes. These figures are not billed API counts. The cohort log contains 562 records, including 420 accepted runs and 1,770 passage readings. Its measured runtime is recorded in [quality.json](../archive/quality/quality.json). It used prepared evidence, not a full 100-team execution.

[The pilot freeze](../archive/reports/pilot.lock.json) records settings, model files, prompts, examples, tool versions and source hashes. [The audit chain](../archive/reports/audit.jsonl) links each response to the request and resolved evidence. Compare the head with [summary.json](../archive/reports/summary.json). Keep the authoritative head, manifest and protected evidence independently. A local user with write access to both log and head could replace them. The pilot freeze is a reproducibility record, not an organizer-approved event freeze.

## 8. Rebuild on another machine

The tested computer uses Python 3.13.17. Start with a copy of the project root, including the archive, data, source, tests, templates, forms, notebooks and launcher. Rebuild the Python environment locally if needed. Saved responses can be replayed without downloading weights. The full live acceptance run also uses Node.js.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
.\Kairos.ps1 verify
```

For fresh model inference, use compatible CPU wheels and the pinned public revisions in [fetch_models.py](../src/cli/fetch_models.py). The recording uses [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Whisper tiny](https://huggingface.co/SYSTRAN/faster-whisper-tiny). The fetch helper verifies the file digests. No API key is needed.

```powershell
python -m pip install -r requirements-live.txt
python -m pip install --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu llama-cpp-python==0.3.18
$env:PYTHONPATH = (Resolve-Path .\src).Path
python .\src\cli\fetch_models.py .\models
.\Kairos.ps1 acceptance-live
```

Preserve the exact source and fixture bytes for replay. A model or prompt change needs a new recorded run and revalidation. The notebook runner creates a fresh output folder and leaves the supplied evidence intact.

