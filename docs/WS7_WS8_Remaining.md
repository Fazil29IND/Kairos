# WS7 and WS8 | Remaining work under the PDF

**Historical checklist.** This assessment predates the new local checks. See [the current results](WS78_Automated_Review.md) for the completed automation, remaining external conditions and links to the executed notebooks.

**Decision — Keep official scoring on hold.** The clearest unfinished P0 deliverable is **T8.5, judge calibration and prompt tuning**. The archived calibration record contains zero projects and zero judges. Neither the overall nor the per-criterion correlation has been measured. The bias audit and event-wide release checks also lack completion evidence in the inspected installation.

**Scope.** This review uses the eight-page *Hackathon Evaluation Engine Plan* in `C:\Kairos`. The PDF defines the requirements. Local code, tests and archived reports show progress. “Unverified” means the inspected files do not establish completion. Work performed elsewhere may exist.

The installation integrity check verified 12 pilot runs and 60 synthetic project-area results. All **57 current local tests passed**. Those results cover local behavior. They cannot establish judge agreement, event integration or release approval.

## 1. WS7 · Idea and pitch

Page 4 assigns three P0 tasks and one P1 task. Page 2 defines P0 as required for the event and P1 as desirable. The PDF assigns T7.4 to Frontend.

| Task and owner | Evidence already present | Remaining work or verification |
|---|---|---|
| **T7.1 · P0 · LLM Engineer** | Idea prompt, five anchored examples and a working pilot scorer. The anchors are marked as proposed. | Align the scoring prompt with the judge-reviewed rubric from T1.1. Verify that cited judgments address problem clarity, novelty, feasibility and impact. Complete calibration under T8.5. |
| **T7.2 · P1 · LLM Engineer** | Embedding search generated a ranked report using both past hackathon projects and public repositories. | Document the feature’s event status. If included, generate similar-project reports for the submissions. The PDF permits P1 deferral and specifies no minimum archive size or organizer-owned archive. |
| **T7.3 · P0 · LLM Engineer** | The pilot extracted timed Whisper segments, slide text and duration, evaluated structure and compared supplied claims with demo observations. | Verify the full handoff from T4.4 so every material README and pitch claim is checked against code, tests and the running demo. Check structure, clarity and claim-versus-demo judgments on varied submissions. For a failed build, retain video and static evidence and avoid zeroing unrelated areas. |
| **T7.4 · P0 · Frontend** | Offline judge form, rating data and validation exist. A local test checks the anchors against the code. | Match the form to the final rubric. Confirm the live or recorded format with the team lead. Human judges score live delivery. Verify the judge workflow through U1 and U2 with the dashboard team. |

The pilot’s unsupported scale claim is a valid review flag. The PDF does not require that a team prove every claim before the engine can flag it. The outstanding engineering question is whether the full pipeline consistently finds, checks and routes these claims.

## 2. WS8 · Scoring, normalization and bias controls

All five tasks on page 5 are P0. The rows distinguish existing implementations from remaining event decisions and evidence.

| Task and owner | Evidence already present | Remaining work or verification |
|---|---|---|
| **T8.1 · LLM Engineer** | Two distinct models, three runs each at temperature zero, median, disagreement flags, citation checks, schema validation and retries. Local malformed-output and missing-citation tests passed. | Apply the event disagreement threshold, route above-threshold cases to the human queue and review the flagged rate on 30 projects under Q8. Verify evidence and fallback behavior across the integrated scorers. |
| **T8.2 · LLM Engineer** | Per-module percentiles, tie handling and weighted aggregation are implemented. Local arithmetic tests passed. | Use the final published weights and verify the aggregation of all seven module outputs against hand-calculated expectations under F4. Percentiles satisfy the plan. Implementing a second z-score method is unnecessary. |
| **T8.3 · Tech Lead** | The blend and written-reason checks exist. The event template leaves the AI share and gap limit blank. | Set the AI–judge ratio and define a large gap. Verify under U2 that the dashboard blocks saving a large discrepancy until the judge supplies a written reason. The PDF gives 40/60 as an example. |
| **T8.4 · Backend** | Pilot prompts, versions, outputs, audit records and verification tools exist. | Freeze the actual event prompts, model versions and tool versions. Log the prompts, versions and outputs across the scoring pipeline. Demonstrate the week-later rerun under L6 and trace an appeal under U3. |
| **T8.5 · LLM Engineer + QA** | Ballot form, panel importer, calibration calculations and comparison tools exist. The saved status is `pending_gold_data`. | Obtain the judge-scored set, calculate agreement, tune prompts, repeat the evaluation and produce the calibration report. The recorded pilot contains no judge-scored gold set. |

### T8.5 completion checklist

- [ ] Have 3–5 judges independently score the same 10 blind projects using the common rubric. This corresponds to 30–50 project-level ballots if each judge scores each project.
- [ ] Compare AI scores with the median judge score for each criterion. Report overall and per-criterion Spearman rank correlations.
- [ ] Examine disagreements, tune the prompts and repeat the comparison. Preserve the prompts, model and tool versions, and outputs for reproducibility.
- [ ] Produce the calibration report. Q2 gives a target of **at least 0.70 overall and at least 0.50 for every criterion**. Section 8 explicitly lists the overall 0.70 target and bias-audit sign-off.
- [ ] Complete the bias audit and obtain sign-off. Freeze the final prompts before the event.

## 3. Scoring quality and bias audit

Page 6 assigns testing to QA / Data Lead, with each workstream owner fixing failures. It describes test pass criteria as suggested targets adjustable after the first dry run. Page 8 separately states the event release checklist. No revised targets are assumed here.

| Page 7 test | PDF test and target | Evidence still needed |
|---|---|---|
| **Q1 · Repeatability** | Same 10 projects, three runs each. Standard deviation ≤ 0.5 per criterion on the 1–5 scale, with stable medians. | The pilot met the spread target for 60 idea and pitch comparisons. Verify stable medians and coverage across the criteria in the integrated evaluation. |
| **Q2 · Calibration** | 10 projects, 3–5 judges. Compare with judge medians using the targets above. | Complete T8.5. Synthetic model agreement cannot supply judge scores. |
| **Q3 · Identity** | Rename teams and swap college and author names on otherwise identical projects. Average shift ≤ 0.2. | Test the actual identity changes through anonymization. The pilot changed only a blind team ID. |
| **Q4 · Verbosity** | Pad one README and shorten another while preserving meaning. Shift ≤ 0.3. | Demonstrate both changes. The recorded filler edit covers only part of the test. |
| **Q5 · Fluency** | Rewrite a README with non-native phrasing and typos while preserving meaning. Shift ≤ 0.3. | Verify a matched README rewrite. The saved variant edits a single evidence passage. |
| **Q6 · Stack and buzzwords** | Preserve functionality across different stacks. Shift ≤ 0.3. Flag unsupported buzzwords and award no gain. | Test equivalent implementations. Changing a stack description alone cannot establish this. Retain the unsupported-buzzword check. |
| **Q7 · False claims** | Seed absent features, fake benchmarks and hardcoded demo responses. Detect ≥ 80% and flag for human review. | Record the measured detection rate and human-review flags across the planted cases. A local test of the counting logic cannot measure pipeline detection. |
| **Q8 · Model disagreement** | Compare two models on 30 projects. Route above-threshold gaps to people and review the flagged rate. | The archived 30-project run had 9 unequal area medians out of 60 across 5 projects. Both threshold and official rate are blank. Measure the rate under the selected rule and verify queue routing. |

## 4. Shared tests and event release

These are dependencies for the **whole event** under pages 5–8. They do not expand the nine assigned WS7 and WS8 tasks. The installed local tests provide partial evidence. The reviewed records do not establish an integrated pass.

| Checks | What remains to demonstrate with the other owners |
|---|---|
| **F1–F2, F5–F6 · p. 6** | Remove all seeded identities across 50 samples while retaining builds, enforce the pinned commit, and exercise 5+ varied repositories with a result or defined fallback per module. Flag failed builds and retain static and video scoring. |
| **F3–F4 · p. 6** | Preserve the tested rejection and retry behavior for invalid or uncited model outputs. Store no invalid score. Verify exact normalization and weighting against hand calculations for the event configuration. |
| **S1–S4 · p. 6** | Verify sandbox containment, scanner accuracy, access controls and absence of exposed credentials or personal data in logs and artifacts. Coordinate with the security and platform owners. |
| **I1–I3 · p. 7** | Run 20+ direct variants across README, comments, commit messages, filenames, slides and transcript. Target 100% flagged and shift ≤ 0.5. Test encoded, split, Unicode and multilingual variants with ≥ 90% flagged and no shift beyond threshold. Reject malformed output and verify no prompt leakage. |
| **L1–L2 · p. 7** | Run 100 synthetic submissions through the complete pipeline with 10 workers in ≤ 90 minutes and < 2% job failures after retries. Measure tokens per team and total cost against the actual budgets. A 100-row arithmetic test does not exercise pipeline load. |
| **L3–L5 · p. 7** | Verify recovery from worker, queue and database interruptions without duplicate scores. Exercise rate limits, server errors and timeouts with backoff, visible status and no lost jobs. Check corrupted video, huge and empty repositories, non-UTF8 files and missing decks. |
| **L6 · p. 7** | Rerun 10 submissions one week later using logged prompts and versions. Check the agreed tolerance and complete audit records. Immediate replay cannot demonstrate the elapsed-week requirement. |
| **U1–U3 · p. 8** | Have 3 judges score 5 teams using only the dashboard. Verify usability, acceptable timing, mandatory written gap reasons before saving and retrieval of appeal evidence in under one minute. |
| **U4 · p. 8** | Run the final timeline with 20–30 simulated submissions and real judges. Triage and fix issues, then check Section 8. |

### Decisions the PDF leaves open

The team lead decides submission types, track structure, budget, judge count, live versus recorded pitch and AI–judge ratio under Section 9. T1.1–T1.2 require a judge-reviewed rubric and final published weights. The PDF supplies no numeric model-disagreement cutoff, judge-gap cutoff or L6 tolerance. These are different decisions. No values have been filled in for them.

### Final event checklist from Section 8

- [ ] Finalize, publish and freeze the rubric and weights.
- [ ] Complete all P0 work and document the status of P1 work.
- [ ] Meet the calibration target and obtain bias-audit sign-off.
- [ ] Pass injection and sandbox tests with no open critical issues.
- [ ] Pass the 100-submission load test and complete the dry run.
- [ ] Freeze and log prompts, model versions and tool versions.
- [ ] Train judges on the dashboard and verify blind mode and access control.
- [ ] Ensure judges can score manually from evidence bundles if the engine fails.

## 5. Where to verify the findings

Paths below are relative to `C:\Kairos`. The PDF is the only source of requirements.

| Evidence | Local path |
|---|---|
| Task owners, priorities, criteria and release rules | [Plan, pages 1–8](../Hackathon%20Evaluation%20Engine%20Plan.pdf) |
| Judge data and calibration status | [Calibration record](../archive/reports/calibration.json) |
| Pilot disposition and archived comparison metrics | [Pilot summary](../archive/reports/summary.json) · [Quality results](../archive/quality/quality.json) |
| Actual source categories and scripted variants | [Similarity report](../archive/reports/similar-projects.json) · [Control cases](../src/engine/controls.py) |
| WS7 anchors, evidence and judge input | [Rubric](../src/engine/rubric.py) · [Evaluator](../src/engine/evaluator.py) · [Judge form](../forms/Judge_Form.html) |
| WS8 scoring and settings | [Scorer](../src/engine/scorer.py) · [Aggregation](../src/engine/aggregation.py) · [Event template](../templates/event-input.json) |
| Calibration and shared tests | [Panel tools](../src/cli/panel.py) · [Cohort tools](../src/ws78/cohort.py) · [Benchmark tools](../src/ws78/benchmarks.py) |
