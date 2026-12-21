# GitHub repository setup

The repository contains source, tests, forms, templates, synthetic fixtures and the frozen pilot archive. Large model weights, installed packages, generated runs and the local management package are excluded from Git.

## Development

Install Python 3.13 and use the commands in [Contributing](../CONTRIBUTING.md). GitHub Actions runs the unit suite on Windows. The full local installation uses additional live dependencies and pinned model weights.

## Local inference

Follow the rebuild instructions in [the technical guide](WS7_WS8.md). The local launcher expects models under `models`. The complete local installation also includes `runtime`, `runs` and `files.sha256`. These are generated or separately supplied assets.

The installation audit and status commands require the full local evidence and manifest. They are intended for the complete installed copy. The CI workflow runs the source-level tests.

## Publishing

Create a repository on GitHub, review the files selected by `git status` and check rights to distribute the plan, archive and other materials. Add the remote URL supplied by GitHub and push your reviewed commit when ready.

No license is assigned here. The owner should choose a license and add it before granting reuse rights. Review the security contact instructions before public release.
