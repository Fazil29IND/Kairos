# Contributing

## Development setup

Use Python 3.13 and Git. From the repository root in PowerShell

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:PYTHONPATH = "src;src/cli"
python -m unittest discover -s tests -v
```

## Changes

Add regression tests for changes to scoring or input handling. Preserve the bytes in the frozen pilot engine and archive. Changes to the operational reader require fresh evidence and verification before release.

Keep models, private submissions, credentials and generated runs out of commits. Review the staged diff before opening a pull request. Include test results and explain any effect on scoring.

The full local audit requires the complete installed evidence and model files. See [repository setup](docs/GITHUB_SETUP.md).
