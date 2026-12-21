# Historical review | WS7 and WS8

This is the baseline that identified seven differences. [Read the updated review](WS78_Automated_Review.md) for the subsequent fix.

[Plan](../Hackathon%20Evaluation%20Engine%20Plan.pdf) · [Live model notebook](../runs/acceptance/Live_Checks.ipynb) · [Executed checks](../runs/verified/WS78_Acceptance.ipynb) · [Machine-readable results](../runs/verified/report.json)

**Scope.** This report covers the installed WS7 and WS8 software. The event status remains **HOLD**. The tests below used synthetic evidence and the two installed models. No judge names, submitted ballots, official weights, event thresholds or human sign-offs were generated.

## Measured results · 19 December 2026

| Check | Result | Interpretation |
|---|---|---|
| [Automated suite](../runs/verified/tests.log) | 71 passed | Includes score tampering, evidence coverage, ballot integrity, aggregation and calibration safeguards. |
| [Fresh inference](../runs/acceptance/paired/cohort.json) | 30 projects, 60 area comparisons, 360 accepted results | The two readers used 509,892 passage prompt tokens as recorded by the harness. This excludes setup and peer modules. |
| [Q1 repeatability](../runs/verified/repeatability.json) | All 120 model and area triples repeated identically | The first 10 projects contributed 40 triples with maximum standard deviation 0.0. Stable answers can still be incorrect. |
| Q3–Q6 matched edits | 12 of 12 met their targets | All revised median shifts were zero. Both unsupported buzzword cases were flagged. |
| Q7 planted claims | 15 of 15 flagged, 0 false positives across five supported controls | Controlled service tests only. |
| Q8 model comparison | Unequal medians decreased from 9 to 7 of 60, across five projects | The revised approach changed the idea results for Team #113 and Team #123. It left all 30 pitch results unchanged. |
| Local injection and schema checks | 24 direct, 10 obfuscated and four output-manipulation cases quarantined. Five malformed responses rejected. | No numeric shift was assigned to a quarantined case. |
| Bad inputs and job replay | Eight local input tests passed. A corrupt MP4 was flagged. All 100 replay jobs completed in 2.939 seconds with 1,200 accepted slots. | Replay timing is specific to this run. It cannot be extrapolated to live model inference. |

**Cases still requiring attention.** Idea medians differed on Teams #124 and #127. Pitch medians differed on #113, #123, #124, #126 and #127. On #129 both models reported 2 despite supplied comparative evidence, and the missing-role safeguard held the result. The raw disagreement counts do not establish which reader is correct.

The [original pilot notebook rerun](../runs/ws78-6685snlm/WS7_WS8-live.ipynb) uses the preserved scorer. The two linked notebooks above cover the new paired reader and acceptance checks. The [verification manifest](../runs/verified/checksums.json) records 35 input files, 126 artifacts and 49 implementation files.

## Read the evidence

1. Start with the [blind evidence packet](../runs/verified/cards/blind-evidence.html). It contains the sources, observations and a blank manual scoring sheet without model ratings. Keep the model review separate from independent judging.
2. Open the [score review](../runs/verified/cards/score-review.html) for six individual results per area and the citations used. The [JSON trace](../runs/verified/trace.json) records the corresponding freeze identifier and audit head.
3. Inspect [unlinked source text](../runs/acceptance/paired-review/coverage.json) and [claim checks](../runs/acceptance/paired-review/claims.json). Unsupported passages receive no automatic proof. An unlinked span can be a title, page number or genuine assertion. It is a prompt for review, never an automatic finding of deception.
4. Review [the queue](../runs/verified/queue.json), [measured model changes](../runs/verified/model-changes.json) and [all possible integer cutoff partitions](../runs/verified/thresholds.json). The two model medians are integers from 1 to 5. Their absolute gap is therefore 0, 1, 2, 3 or 4. The sweep shows what each possible partition would route. No operating cutoff was selected.

## What changed and why

### WS7 · Idea and pitch, page 4

**T7.1.** The original 5-versus-1 incident is explained in the [historical investigation](WS7_WS8.md). The corrected pilot still had a wording sensitivity. In a controlled school-bus example, one reader mistook a demonstrated action for a problem. It then depended on the README to recognize the action. Padding that README or introducing typos changed the idea median from 3 to 2.5, exceeding the suggested 0.3 limit.

Providing demo context alone fixed the edits but introduced a different disagreement on Team #117. The [operational reader](../src/ws78/paired.py) now preserves the original wording and adds a second view only for a whole idea passage matching one supported quote with a linked demonstration. It averages each model’s own two role-similarity vectors before the existing rubric logic. The original and contextual readings remain in the audit log. The correction changes neither the number of independent models nor the three runs per model. Pitch uses verbatim passages. Partial matches, disputed claims and tests without a supporting demonstration receive no demo prefix.

The pilot still gives 3 for idea and 3 for pitch from both models. A single reservation and rejection in sequence support the observed booking flow. They cannot support the separate claim of one million simultaneous requests. Neither area has an eligible event score.

**T7.2.** The [fresh comparison report](../runs/acceptance/prepared/similar-projects.json) ranks three past hackathon projects and three public repositories. Pantry Share was the closest in this collection. Similarity is a lead for feature comparison. It establishes neither copying nor universal novelty. This item is P1.

**T7.3.** The [prepared media](../runs/acceptance/prepared/media.json) contains 12 slide lines, seven Whisper segments and a duration of 24.091 seconds. The new coverage pass records exact unlinked text with source offsets. A trusted upstream verification is still needed for the meaning of general claims. The engine does not run participant code. Its QA programs are controlled fixtures.

**T7.4.** The [judge form](../forms/Judge_Form.html) captures content and live delivery separately. The receiving command validates the saved ballot against the authoritative matrix, enforces a written reason for a gap strictly above the configured limit and refuses to overwrite duplicate ballots. Delivery remains separate. Live ballot import preserves its timestamp and justification.

### WS8 · Scoring, normalization and bias, page 5

| Task | Implemented behavior |
|---|---|
| T8.1 | Two distinct model files, three runs each at temperature zero, citation validation, retry checks, model medians and a traceable review queue. |
| T8.2 | `ai-total` computes the weighted midrank percentiles of seven eligible modules before any judge ballots exist. Missing areas, unresolved citations, unapproved holds and substituted scores block the calculation. |
| T8.3 | `receive` validates a single pitch ballot before persistence. `live-blend` joins a complete matching set of validated pitch ballots with the other judge ratings, checks written reasons and keeps live delivery observations separate. |
| T8.4 | Clearance and evidence export compare the score files with the audited decisions. Changed score, queue or coverage exports cause rejection. The new reader, data and tool versions are recorded. The elapsed-week check rejects an early comparison. |
| T8.5 | `calibrate` reports correlations and ranks criterion errors by magnitude. `calibration-pair` compares two matrices against the same blind ballots, weights and evidence. Original AI results are required. Reviewer overrides cannot be recycled as AI predictions. |

### What the automated checks establish

The [matched comparisons](../runs/verified/paired-edits.json) exercise controlled team, college and author fields, padding and shortening, a meaning-preserving typo rewrite, unsupported buzzwords and equivalent Python and Node.js reservation operations. The identity fixture strips known headers. It does not validate the full WS2 anonymizer. The two programs establish equivalence on the five executed requests only.

The [Q7 cases](../runs/verified/q7/cases.json) compare predicted and measured outcomes in a controlled service. They cover missing features, exaggerated counts and hardcoded replies. [Flagged items](../runs/verified/q7/queue.json) retain the exact claim and observation location. The tests establish detection on these cases. They cannot establish accuracy for arbitrary WS4 repositories.

The [local injection checks](../runs/verified/injection/injection-report.json) use 24 direct, 10 obfuscated and four output-manipulation cases. Quarantined cases stop before model inference. Score shift remains unmeasured for those cases. The check is local to the text screening and scoring path. WS5 integration and the full sandbox tests are separate.

The [load exercise](../runs/verified/load/result.json) uses ten local threads and 100 blind job IDs, with the same verified model responses for one synthetic project. Six failures simulate timeout and rate-limit or server errors. The retry delays are recorded without sleeping. The exercise measures review throughput and unique score slots. It cannot measure full intake, build, worker recovery or fresh inference at 100-team scale.

## Run the software

In PowerShell, start in `C:\Kairos`. Every action writes to a new location unless it is validating existing input. A fresh acceptance run requires the installed models, local Python environment and Node.js for the second controlled implementation.

```powershell
Set-Location -LiteralPath 'C:\Kairos'
.\Kairos.ps1 status
.\Kairos.ps1 test
.\Kairos.ps1 acceptance -InputPath .\runs\acceptance
.\Kairos.ps1 acceptance-live
```

The third command verifies the supplied live records, executes the acceptance notebook in Jupyter and runs the local automated checks again. The fourth performs fresh media preparation and model inference before executing both notebooks. It takes longer. The original `live` and `verify` commands remain available to reproduce the historical pilot.

The following examples can operate directly on the supplied synthetic run.

```powershell
.\Kairos.ps1 trace -InputPath .\runs\acceptance\paired-review
.\Kairos.ps1 cards -InputPath .\runs\acceptance\paired-review
.\Kairos.ps1 queue -InputPath .\runs\acceptance\paired
```

### Commands that depend on event data

The paths below describe inputs from the other workstreams. The package contains blank templates and separate synthetic exercises. The AI-only command needs no ballots. The two blend commands and the calibration comparison require independent records.

```powershell
.\Kairos.ps1 ai-total -InputPath .\inputs\event.json -OutputPath .\runs\ai.json
.\Kairos.ps1 receive -InputPath .\inputs\event.json -SpecPath .\inputs\pitch.json -OutputPath .\runs\ballots
.\Kairos.ps1 live-blend -InputPath .\inputs\event.json -Ballots .\runs\ballots -OutputPath .\runs\advisory.json
.\Kairos.ps1 calibration-pair -InputPath .\gold\baseline.json -SpecPath .\gold\candidate.json -Ballots .\gold\ballots -OutputPath .\runs\comparison.json
```

For `queue` the optional `-ModelGap` argument evaluates a supplied model-disagreement rule. A blank setting leaves the official rate undefined. The judge discrepancy policy comes from the event matrix and is separate. For `week-check`, the input is the complete live data directory and `-Tolerance` must come from the event. The [baseline](../runs/verified/week-later-baseline.json) records the first ten team IDs and earliest eligible UTC time.

## What still prevents event sign-off

Pages 5–8 require judge calibration and human judgment. The [calibration record](../archive/reports/calibration.json) has zero gold projects and zero judges. Q2 requires 10 projects scored by 3–5 judges, with suggested Spearman targets of at least 0.70 overall and 0.50 for every criterion. The wording correction is engineering work on synthetic data. No judge-calibrated prompt claim follows from it.

Published rules, final weights, gap settings and the blend ratio remain open. The remaining event checks include complete peer-module integration, the week-later comparison, full pipeline load and recovery, sandbox and scanner verification, the dashboard walkthrough, training, real-judge dry run and sign-off. Section 8 keeps the final call with people. No official ranking was produced.
