# WS7 and WS8 | Run and verify the scoring review

The [management review](WS78_Automated_Review.md) explains the findings. The files under `runs/acceptance` and `runs/verified` preserve the previous experiment. The [latest live inputs](../runs/final-verification/inputs/Live_Checks.ipynb) and [acceptance results](../runs/final-verification/WS78_Acceptance.ipynb) are in `runs/final-verification`. The earlier correction is preserved in `runs/evidence-review` and `runs/review-verified`. All three exercises use the same synthetic submissions. None supplies judge labels.

## Check the delivered copy

Run `.\Kairos.ps1 audit` with the local Python 3.13 environment, PyMuPDF, PowerShell and Node.js available. This reads the installed files, checks the delivery inventory and reports any differences. The [final report](Final_Check.md) explains coverage, historical versions and limitations.

## Reproduce the review

Run these commands from the installed project in PowerShell. Each command creates a new result directory unless it is only inspecting files.

```powershell
Set-Location -LiteralPath 'C:\Kairos'
.\Kairos.ps1 status
.\Kairos.ps1 test
.\Kairos.ps1 acceptance -InputPath .\runs\final-verification\inputs
```

The last command opens a new Jupyter kernel, validates the two recorded model runs, calculates the differences and reruns the local checks. For a complete fresh run of the media preparation, earlier model configuration, revised model configuration and both notebooks, use the following command. It uses the local model files and Node.js for one controlled implementation.

```powershell
.\Kairos.ps1 acceptance-live
```

The historical `live`, `verify` and `cohort` actions preserve the original pilot implementation. Use `score` and `real-cohort` for new submissions with the revised reader.

## Inspect a case

```powershell
.\Kairos.ps1 trace -InputPath .\runs\final-verification\inputs\paired-review
.\Kairos.ps1 cards -InputPath .\runs\final-verification\inputs\paired-review
.\Kairos.ps1 queue -InputPath .\runs\final-verification\inputs\paired
```

The [blind packet](../runs/final-verification/cards/blind-evidence.html) and [score review](../runs/final-verification/cards/score-review.html) are separate. The latter contains model scores and should remain separate during blind judging. The optional `-ModelGap` checks a specified routing rule. The PDF leaves the numeric cutoff open. Unresolved cases stay in the [queue](../runs/final-verification/queue.json).

## Follow the evidence

- [All 60 comparisons](../runs/final-verification/all-comparisons.json) preserve both model medians, flags and selected sources.
- [Case-level evidence](../runs/final-verification/case-evidence.json) contains the original and revised bases, supporting observations, and diagnostic replays. A neutralized passage has no vote for a core role during that diagnostic. The recorded source and claim ledger remain intact.
- [Per-model repeatability](../runs/final-verification/repeatability.json) covers the three runs for each project and area. [Matched edits](../runs/final-verification/paired-edits.json) cover controlled changes to known metadata, README wording, unsupported buzzwords and two implementations of a reservation operation.
- [The reader](../src/ws78/evidence_roles.py) records raw and contextual readings separately. A zero vector on an auxiliary passage denotes exclusion from the problem and action decision. It is not a zero-point award. [The diagnostic code](../src/ws78/diagnostics.py) verifies the input text digests and recomputes the effective readings.
- [The planned week-later check](../runs/final-verification/week-later-baseline.json) keeps the original timestamps and first ten project IDs. The `week-check` action requires a supplied tolerance and checks the time interval, model and tool versions. An immediate rerun cannot satisfy L6.

## Event commands

These examples depend on complete, anonymized event records. The installed sample remains synthetic.

```powershell
.\Kairos.ps1 prepare -InputPath .\inputs\001 -OutputPath .\runs\001-prepared
.\Kairos.ps1 score -InputPath .\runs\001-prepared\blind-bundle.json -OutputPath .\runs\001-review
.\Kairos.ps1 ai-total -InputPath .\inputs\event.json -OutputPath .\runs\ai.json
.\Kairos.ps1 receive -InputPath .\inputs\event.json -SpecPath .\inputs\pitch.json -OutputPath .\runs\ballots
.\Kairos.ps1 live-blend -InputPath .\inputs\event.json -Ballots .\runs\ballots -OutputPath .\runs\advisory.json
.\Kairos.ps1 calibration-pair -InputPath .\gold\baseline.json -SpecPath .\gold\candidate.json -Ballots .\gold\ballots -OutputPath .\runs\comparison.json
```

Seven eligible modules and published weights are required for weighted aggregation. The blend and calibration commands also require real records. The PDF gives an example blend ratio. It does not set an event-specific ratio or a numeric gap limit. Keep judge calibration separate from synthetic regression testing.
