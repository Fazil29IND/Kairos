# Kairos final check | WS7 and WS8

**19 December 2026 · Ready for a controlled demonstration. Official rankings remain on hold.**

[Management ZIP](../Kairos_Scoring_Review.zip) · [One-page brief](Kairos_Scoring_Review.pdf) · [Seven-case investigation](WS78_Automated_Review.md) · [Runbook](WS78_Runbook.md)

## What the rerun established

Both local models independently evaluated idea and pitch for 30 synthetic projects. Their medians differed on seven of 60 comparisons with the earlier reader and on zero with the revised reader. The 60 pairs of before-and-after ratings matched the preceding experiment. Nine comparisons changed, including two on Team #129 where both models had originally agreed. This is evidence of repeatability on the development set. Accuracy against judges remains unmeasured.

| Check | Result | Primary record |
|---|---|---|
| Jupyter | Fresh model evaluation and acceptance notebooks completed. Separate pilot replay and validation notebooks also completed. | [Live](../runs/final-verification/inputs/Live_Checks.ipynb) · [Acceptance](../runs/final-verification/WS78_Acceptance.ipynb) · [Pilot](../runs/ws78-pa9nn74j/WS7_WS8-replay.ipynb) · [Validation](../runs/final-check/Validation.ipynb) |
| Scoring | 360 accepted model runs per configuration. All 120 groups of three revised scores were stable. All event scores remain ineligible. | [Comparison data](../runs/final-verification/all-comparisons.json) · [Repeatability](../runs/final-verification/repeatability.json) |
| Local regression tests | 86 of 86 passed, including five new checks for input handling and reader selection. A deliberately split score still triggers review. | [Test log](../runs/final-verification/tests.log) |
| Matched variants | All 12 local comparisons met their test criteria. | [Variant results](../runs/final-verification/paired-edits.json) |
| Claims and malformed inputs | All 15 planted false claims were flagged. All five supported controls passed. Eight local bad-input cases passed. | [Q7](../runs/final-verification/q7/measured/q7-report.json) · [Media checks](../runs/final-verification/bad-inputs/media-test.json) |
| Injection handling | All 38 local cases were quarantined. Withheld scores leave score shift unmeasured. One additional live test verified the current reader and held the flagged input. | [Local suite](../runs/final-verification/injection/injection-report.json) · [Live check](../runs/final-check/injection/injection-report.json) |
| Load exercise | 100 saved-response jobs completed with 1,200 accepted slots and zero job failures. Full submission intake, building and deployment were outside this replay. | [Replay results](../runs/final-verification/load/result.json) |
| Judge workflows | Both offline forms passed synthetic interaction and JSON export tests, including independent ratings and the written gap explanation. No vote was submitted. | [Form receipts](../runs/final-check/form-tests.json) · [Command checks](../runs/final-check/command-tests.json) |
| Delivery | The four-file ZIP passed its integrity test. The PDF and case evidence match the local originals and all 60 CSV rows match the executed results. | [Findings](WS78_Automated_Review.md) · [Run checksums](../runs/final-verification/checksums.json) |

## Corrections made in this pass

- **Score consistency.** Batch scoring now checks unlinked evidence just as single-project scoring does. Referenced bundles reject duplicate keys. Single-project input also accepts a UTF-8 byte-order mark. The [single result](../runs/final-check/single/scores.json) and [batch result](../runs/final-check/cohort/cohort.json) both return 3 and 3 from the models for each area, with matching review flags.
- **Reader selection.** The live injection command now uses the same evidence reader as operational scoring. Its [lock](../runs/final-check/injection/injection.lock.json) records the reader version. The original pilot stays reproducible.
- **Installation checks.** The status command rejects missing, empty, duplicate, external and mismatched manifest entries. It reports the availability of local weights and verifies the latest inputs, code and result files alongside the original pilot.
- **Evidence and documentation.** Restored 26 broken historical links to 24 distinct targets. Recovered all nine original diagnostic exports by hash. The [history guide](../runs/diagnosis/README.md) separates the original evidence, superseded manifests and interrupted attempt from the successful runs. Updated the [workflow](Workflow.md), [rebuild instructions](WS7_WS8.md) and [runbook](WS78_Runbook.md). Timing and token counts in the report now come from the current run.

## Installation integrity

The [delivery inventory](../runs/final-check/inventory.json) covers **2,161 files across 279 directories**, including the project root, historical copies and packaged libraries. It records byte lengths, SHA-256 hashes, dependency versions and category totals. The inventory is the 2,162nd file. It excludes itself from the hash list and is read back after creation.

- Python source was compiled for syntax. PowerShell files were parsed. The checks validated notebook structure and saved outputs, data files, audit chains, local Markdown links, embedded form scripts, PDF page rendering, WAV frame counts and ZIP contents.
- All eight local model assets matched their pinned hashes. The 878 installed runtime files matched their package listings. All 619 entries with vendor hashes matched. The 52 omitted wheel entries comprise 12 external command launchers and 40 auxiliary build, conversion or duplicate library files. The local model and media paths ran successfully without them.
- Empty files are package markers or initializers. The malformed video samples are intentional negative-test inputs with passing rejection records. The empty IPython directories support the notebook runtime.
- The scan checks local content. It does not test external websites, certify every possible submission or establish independent custody of the audit records.

Run the following commands from PowerShell to repeat the installation checks without generating new model scores.

```powershell
Set-Location -LiteralPath 'C:\Kairos'
.\Kairos.ps1 status
.\Kairos.ps1 audit
```

## Conditions for official judging

The [evaluation plan](../Hackathon%20Evaluation%20Engine%20Plan.pdf), pages 4–8, requires real calibration for T8.5 and Q2. There were no judge ballots for the required 10 projects and 3–5 judges, so neither overall nor per-criterion correlation is available. The novelty exercise used supplied sample references. It does not establish coverage of an event archive. A numeric disagreement threshold, event weights and a blend policy were not supplied.

The [week-later baseline](../runs/final-verification/week-later-baseline.json) records 26 December 2026 at 13:56:34 UTC as the first full second after the required interval. The comparison also needs an agreed tolerance. The plan calls for signed bias review, frozen published rules, sandbox and injection checks, a complete 100-submission load test, a dry run, trained judges, access checks and a manual fallback. The local results do not establish those event-wide conditions. No event ranking was produced.
