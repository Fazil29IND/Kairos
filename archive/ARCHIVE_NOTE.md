# Immutable Pilot Archive

These directories preserve the exact recorded bytes from the original local pilot and diagnostic verification. **Do not modify or overwrite any file inside `archive/` or `data/pilot_fixture/`.**

| Directory | Contents | Recorded Lock / Head |
|---|---|---|
| `archive/reports/` | Revised two-model pilot run (12 accepted runs, 24 verified records, HOLD status, `calibration.json` pending) | Freeze: `e3b814de0f521ac7665f9cb1f6b5fbe406b2fbc37477d23492435dbd4d84447d` · Head: `a2cb328d8c41441839c8cb56cce98bb8fae3bf52e43af6e5de7259e585cd9ea0` |
| `archive/quality/` | 30-project synthetic regression cohort (420 accepted runs, 9/60 model median differences) | Freeze: `485a403f409c37955f27fdb118caf84f7b0f1993e545873a4fe2b87550e710e1` · Head: `7475522056eb2d80910973f2008da89f14bc428371615b04f87fdb0f8ad94088` |
| `archive/diagnostics/` | Reproduction of original v1 5-versus-1 prompt/grammar failure (`probe-run.json`) | Verified by `tests/test_regression.py` |

The 9 original core files in `src/engine/` and the legacy runner `src/cli/validate_cohort.py` remain byte-for-byte identical to the hashes recorded in `archive/reports/pilot.lock.json` and `archive/quality/quality.lock.json`. New operational WS7/WS8 tooling lives separately in `src/ws78/`.

Run `.\Kairos.ps1 status` from `C:\Kairos` to re-verify all archived digests, model weights, and the workspace `files.sha256` manifest.
