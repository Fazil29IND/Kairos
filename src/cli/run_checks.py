"""CLI runner for WS7/WS8 verification harnesses (Q7, I1-I3, L5, L6) and T8.4 manifest aggregation."""
import argparse
import json
import os
from pathlib import Path

from engine.aggregation import require
from engine.pilot import provisioned
from engine.scorer import Local
from ws78.evidence_roles import EvidenceRoles
from ws78.benchmarks import run_q7, run_injection_suite, run_l5_bad_inputs, run_l6_live_rerun
from ws78.manifest_agg import aggregate_manifests


def _read(path):
    def unique(pairs):
        require(len(pairs) == len(dict(pairs)), "Duplicate key in input")
        return dict(pairs)

    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="check", required=True)

    p_q7 = sub.add_parser("q7", help="Run Q7 planted fake-claims detection harness")
    p_q7.add_argument("spec", type=Path)
    p_q7.add_argument("output_dir", type=Path)

    p_inj = sub.add_parser("injection", help="Run I1-I3 prompt-injection harness")
    p_inj.add_argument("spec", type=Path)
    p_inj.add_argument("output_dir", type=Path)
    p_inj.add_argument("--live", action="store_true", help="Also measure score shift and leakage with WS_MODELS")

    p_l5 = sub.add_parser("l5", help="Run deterministic L5 bad-input harness")
    p_l5.add_argument("output_dir", type=Path)

    p_l6 = sub.add_parser("l6", help="Run fresh L6 live inference re-run against a recorded directory")
    p_l6.add_argument("previous_dir", type=Path)
    p_l6.add_argument("bundle", type=Path)
    p_l6.add_argument("output_dir", type=Path)
    p_l6.add_argument("--tolerance", type=float, required=True, help="Explicit tolerance in rubric points [0, 4]")

    p_man = sub.add_parser("manifest", help="Aggregate T8.4 cross-workstream audit manifests")
    p_man.add_argument("spec", type=Path)
    p_man.add_argument("output_file", type=Path)

    args = parser.parse_args()
    try:
        if args.check == "q7":
            res = run_q7(_read(args.spec), args.output_dir)
            print("Q7 detection_rate:", res["detection_rate"], "| meets_target:", res["meets_target"])
        elif args.check == "injection":
            backend = None
            if args.live:
                if not os.getenv("WS_MODELS"):
                    parser.error("Set WS_MODELS for --live injection evaluation")
                backend = EvidenceRoles(provisioned(Path(os.environ["WS_MODELS"])))
            try:
                res = run_injection_suite(_read(args.spec), args.output_dir, backend=backend)
            finally:
                if backend is not None:
                    backend.close()
            print("I1 direct_flag_rate:", res["direct_flag_rate"], "| I2 obfuscated_flag_rate:", res["obfuscated_flag_rate"])
        elif args.check == "l5":
            res = run_l5_bad_inputs(args.output_dir)
            print(f"L5 passed {res['passed']}/{res['total']} checks (all_passed={res['all_passed']})")
            if not res["all_passed"]:
                raise SystemExit(1)
        elif args.check == "l6":
            if not os.getenv("WS_MODELS"):
                parser.error("Set WS_MODELS for fresh L6 live inference")
            from ws78.grounded import Grounded
            lock=args.previous_dir/"review.lock.json"
            from ws78.paired import Paired
            name=_read(lock).get("reader",{}).get("name") if lock.exists() else "original"
            cls={"evidence-roles-v3":EvidenceRoles,"paired-idea-v2":Paired,"demonstrated-idea-v1":Grounded,"original":Local}.get(name)
            if not cls: parser.error("Unknown recorded reader")
            backend = cls(provisioned(Path(os.environ["WS_MODELS"])))
            try:
                res = run_l6_live_rerun(args.previous_dir, args.bundle, args.output_dir, backend, args.tolerance)
            finally:
                backend.close()
            print("L6 within_tolerance:", res["within_tolerance"], "| all_lock_fields_match:", res["all_lock_fields_match"])
        elif args.check == "manifest":
            res = aggregate_manifests(_read(args.spec), args.output_file)
            print("event_freeze_ready:", res["event_freeze_ready"], "| pending_areas:", res["pending_areas"])
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error("Held for review. " + str(exc))


if __name__ == "__main__":
    main()
