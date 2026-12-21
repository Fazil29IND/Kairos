# Kairos | Why seven model scores differed

**Engineering review · 19 December 2026 · WS7 and WS8**

**The revised models agreed on all 60 comparisons in a rerun of 30 synthetic projects.** The earlier run had seven differences across five projects. The fix changed how the readers identify the user’s problem and the demonstrated action. Both models still score independently. No model votes were discarded or replaced.

**Recommendation.** Use the corrected build for a controlled demonstration. Keep official rankings on hold. The same examples informed the correction and the rerun, and no judge-scored projects were supplied. Agreement on this set cannot establish scoring accuracy.

[One-page management brief](Kairos_Scoring_Review.pdf) · [Live Jupyter run](../runs/final-verification/inputs/Live_Checks.ipynb) · [Executed verification notebook](../runs/final-verification/WS78_Acceptance.ipynb) · [All 60 comparisons](../runs/final-verification/all-comparisons.json)

## Results at a glance

| Measure | Previous run | Revised run |
|---|---:|---:|
| Idea comparisons with unequal medians | 2 / 30 | 0 / 30 |
| Pitch comparisons with unequal medians | 5 / 30 | 0 / 30 |
| Total comparisons with unequal medians | 7 / 60 (11.7%) | 0 / 60 (0%) |
| Projects with at least one difference | 5 / 30 | 0 / 30 |
| Recorded time for 30 projects | 272.98 seconds | 243.48 seconds |
| Passage prompt tokens, excluding setup | 509,892 | 575,238 |

Each comparison pairs the Qwen3 and SmolLM2 medians for one area on one project. Each median uses three temperature-zero runs. The same project evidence, model files, rubric and point rules were used in both runs. These are raw differences. The plan leaves the official disagreement threshold unspecified.

Passage token use changed by +12.8%. The times describe these local runs only. Other checks ran on this computer during the exercise, so these measurements cannot predict event throughput.

## The seven cases

Numbers are **Qwen3 / SmolLM2** on the 1–5 scale. Repeated team numbers refer to separate assessments of idea and pitch.

| Team and area | Before | After | Original cause |
|---|---:|---:|---|
| #124 · idea | 2 / 4 | **4 / 4** | Qwen3 treated buying parts already in stock as a product action. SmolLM2 identified the redundant purchase as the need. |
| #127 · idea | 2 / 5 | **5 / 5** | Both missed the recurring problem. SmolLM2 instead used a missing-ID error as the need. Removing only that error’s role took its old rating from 5 to 2. |
| #113 · pitch | 3 / 2 | **3 / 3** | SmolLM2 classified sending the delay alert as a problem by a narrow margin. Qwen3 recognized an action. |
| #123 · pitch | 4 / 2 | **4 / 4** | SmolLM2 read uploading revisions as a problem. It chose the text-only trial limit as its strongest problem statement and found no action. |
| #124 · pitch | 2 / 4 | **4 / 4** | Qwen3 recognized the stock lookup but missed the need. SmolLM2 could also use the one-shop trial limit as a substitute problem when the original need was removed. |
| #126 · pitch | 5 / 2 | **5 / 5** | SmolLM2 read publication and offline saving as a problem. In a diagnostic replay, Qwen3 could substitute the sync requirement for the main action. |
| #127 · pitch | 5 / 2 | **5 / 5** | SmolLM2 treated the lamp lookup as a problem and selected the missing-ID exception as the strongest need. It found no main action. |

**A separate error was hidden by agreement.** On Team #129 both models originally scored 2 in each area. Qwen3 missed the need and SmolLM2 missed the action. They now distinguish engineers repeatedly investigating identical errors from the upload that groups those errors. Both returned 5 for idea and pitch under the current rubric. Those two changes are outside the seven original disagreements. The other 51 previously matching comparisons retained their model medians.

## Why it happened and what changed

The old reader selected a single role for each passage. A sentence describing an unwanted activity could sound like a feature. The pitch reader also classified an action without the linked demonstration, and a limitation or failure example could fill in for a missing problem. The rubric requires both a problem and an action before awarding level 3 or higher. One role error could therefore change a score by three points.

1. **Separate existing work from product behavior.** Additional examples contrast wasteful or repeated work with user actions. They contain no project IDs or assigned ratings.
2. **Use the linked demonstration.** For a single exact, fully supported quote, each reader compares the original text, a version identified as a demo and a version including the observed result. The reader averages its own role similarities. The two models never receive each other’s answers.
3. **Keep supporting evidence in the right role.** A verified scope limit, comparison or exception still supports its own rubric condition. It cannot substitute for the main need or action. Missing, disputed and partial links receive no demo context.

These are implementation choices under the plan’s evidence and consistency requirements. The plan specifies neither these prompt details nor an agreement target of 100%.

## Evidence for each correction

The [case-level audit](../runs/final-verification/case-evidence.json) includes the readings, evidence links and diagnostic replays for each changed case.

### Team #124 · Idea · Inventory purchases

Both distinguish wasteful ordering from the mechanic’s stock lookup. The comparison test supports the higher idea level.

- **Need** (P1, deck.pdf:p1:L1) — Repair shops order parts they already have.
- **Action** (P2, recording:5-10s) — A mechanic enters a part number and sees current stock.
- **Observation** (D1, demo.log:L1) — The queried part showed two available units.

### Team #127 · Idea · Repeated streetlight reports

Both use repeated reports as the need and the lamp lookup as the action. The error remains an exception. X1 and X2 supply the comparison and repeat trial.

- **Need** (P1, deck.pdf:p1:L1) — Councils receive repeated streetlight reports.
- **Action** (P2, recording:5-10s) — A resident marks a lamp and sees existing reports.
- **Observation** (D1, demo.log:L1) — The second request linked to the open repair.

### Team #113 · Pitch · School bus delays

The parent display confirms the alert. The claim of serving one million people remains unverified and receives no credit.

- **Need** (P1, deck.pdf:p1:L1) — Parents cannot tell when the school bus is late.
- **Action** (P2, recording:5-10s) — A driver sends a delay alert to families.
- **Observation** (D1, demo.log:L1) — The parent view displayed the driver's delay alert.

### Team #123 · Pitch · Translation revisions

Both identify missed edits as the problem. The observed highlighting supports the upload workflow. The text-only restriction remains a limit.

- **Need** (P1, deck.pdf:p1:L1) — Translators miss changes to source files.
- **Action** (P2, recording:5-10s) — A reviewer uploads revisions and changed lines are highlighted.
- **Observation** (D1, demo.log:L1) — Only the revised line was highlighted.

### Team #124 · Pitch · Inventory demonstration

Both use unnecessary purchases as the problem, the stock lookup as the action and the one-shop restriction only as a limit.

- **Need** (P1, deck.pdf:p1:L1) — Repair shops order parts they already have.
- **Action** (P2, recording:5-10s) — A mechanic enters a part number and sees current stock.
- **Observation** (D1, demo.log:L1) — The queried part showed two available units.

### Team #126 · Pitch · Offline trail closures

Both use the published closure and offline map workflow. The demo shows the saved closure in airplane mode. The sync requirement stays a limitation.

- **Need** (P1, deck.pdf:p1:L1) — Hikers miss trail closures during poor reception.
- **Action** (P2, recording:5-10s) — A ranger publishes closures and hikers save maps offline.
- **Observation** (D1, demo.log:L1) — The saved closure was visible in airplane mode.

### Team #127 · Pitch · Streetlight lookup

Both identify repeated reports and the lookup workflow. The linked demo records the second request joining an open repair. The blank-ID case supports exception handling only.

- **Need** (P1, deck.pdf:p1:L1) — Councils receive repeated streetlight reports.
- **Action** (P2, recording:5-10s) — A resident marks a lamp and sees existing reports.
- **Observation** (D1, demo.log:L1) — The second request linked to the open repair.

## Verification and limitations

- **360 accepted model runs.** All 120 of 120 three-run groups returned identical levels. Each of the seven original differences was resolved without introducing another.
- **86 automated tests passed.** The tests include a deliberate 1-versus-5 split that must still raise a disagreement flag. The 12 matched identity, wording, stack and buzzword comparisons all met the local targets.
- **Audit checks.** The verification notebook reconstructed the model inputs from the source and demonstration links, recalculated the eligible role readings and reproduced the levels. Diagnostic replays remove one passage’s role contribution while retaining the evidence. They do not alter the scored submissions.
- **Remaining limitations.** The outputs rely on the supplied claim links. A slide number and an audio timestamp alone cannot establish presentation order. Sequence flags, the unsupported scale claim and synthetic-data holds remain visible. No result was released as an event score.
- **Presentation order.** Eighteen pitch comparisons retain a sequence flag, up from 17. The supported problem and action often come from different media. A reviewer would need to check their order against the original presentation.
- **Event decision.** Pages 5–8 of the [plan](../Hackathon%20Evaluation%20Engine%20Plan.pdf) require a 10-project gold set scored by 3–5 judges, calibration and bias sign-off. The suggested Q2 targets are at least 0.70 overall Spearman correlation and at least 0.50 per criterion. The local gold set contains no ballots. Full event checks, including the week-later comparison, are separate.

### Supporting records

[Previous run](../runs/final-verification/inputs/cohort/cohort.json) · [Revised run](../runs/final-verification/inputs/paired/cohort.json) · [Comparison summary](../runs/final-verification/comparison-summary.json) · [Regression tests](../runs/final-verification/tests.log) · [Review queue](../runs/final-verification/queue.json) · [Checksums](../runs/final-verification/checksums.json) · [Operating instructions](WS78_Runbook.md) · [Final installation audit](Final_Check.md)
