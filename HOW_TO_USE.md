# How to use Kairos

## 1. Open PowerShell

```powershell
Set-Location -LiteralPath 'C:\Kairos'
.\Kairos.ps1 status
.\Kairos.ps1 test
```

The launcher configures the local Python runtime and model paths. Status checks the installation. Tests check the software.

## 2. Prepare a submission

Create a new folder such as `C:\Kairos\inputs\001` with these files.

- `deck.pdf` — pitch slides
- `pitch.wav` — recording, or use the filename specified in `submission.json`
- `references.json` — the approved reference corpus with IDs and summaries
- `submission.json` — copy `templates\submission.json` and fill in the blind team ID, summary, recording filename and language where known

Use the actual upstream anonymization clearance before setting `anonymization_verified` to true. Supply verified claim links and observations when available. Leave the disagreement limit null until the event publishes a policy. The sample files in `data\pilot_fixture` are synthetic.

## 3. Prepare and score

```powershell
.\Kairos.ps1 prepare -InputPath .\inputs\001 -OutputPath .\runs\001-prepared
.\Kairos.ps1 score -InputPath .\runs\001-prepared\blind-bundle.json -OutputPath .\runs\001-review
```

Both local models score idea and pitch. Use a new output directory for each run. Preparation and scoring may take several minutes.

## 4. Read results

Open `runs\001-review\scores.json` for scores, evidence citations and flags. Check `review-queue.json` for unresolved cases and `audit.jsonl` for the recorded trail. Review `runs\001-prepared\coverage.json` for unlinked evidence. Keep judge scores blind until independent ratings are recorded.

## 5. Verify the installation

```powershell
.\Kairos.ps1 audit
.\Kairos.ps1 acceptance -InputPath .\runs\final-verification\inputs
```

The acceptance command reruns the verification notebook using saved live evidence. To run fresh synthetic model inference and notebooks, use `.\Kairos.ps1 acceptance-live`. This creates a new run and can take considerable time.

## Troubleshooting

- Check `status` if models or dependencies fail to load.
- Check the input filenames and required JSON fields if preparation fails.
- Choose a new output folder if one already exists.
- Review flags and source evidence before using any result.

## Further reading

See [the full runbook](docs/WS78_Runbook.md) and [final checks](docs/Final_Check.md). Official rankings remain on hold pending real judge calibration and the event acceptance checks specified in the plan.
