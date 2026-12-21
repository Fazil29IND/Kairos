"""CLI for generalized Q1 / Q3-Q6 / Q8 cohort evaluation on supplied blind bundles."""
import argparse
import json
import os
from pathlib import Path

from engine.aggregation import require
from engine.pilot import provisioned
from ws78.evidence_roles import EvidenceRoles
from ws78.cohort import run_cohort
from ws78.handoff import preflight


def _read(path):
    def unique(pairs):
        require(len(pairs) == len(dict(pairs)), "Duplicate key in input")
        return dict(pairs)

    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def read_projects(spec):
    """Use the same coverage review as score for both inline and file inputs."""
    data = _read(spec)
    require(isinstance(data, dict) and isinstance(data.get("projects"), list)
            and data["projects"], "Supply at least one blind bundle")
    prepared = []
    for item in data["projects"]:
        bundle = _read(spec.parent / item) if isinstance(item, str) else item
        require(isinstance(bundle, dict) and isinstance(bundle.get("evidence"), dict)
                and isinstance(bundle.get("claims", []), list), "Invalid blind bundle")
        flags = bundle.get("flags", [])
        require(isinstance(flags, list) and all(isinstance(f, str) for f in flags),
                "Invalid blind bundle flags")
        checked, _ = preflight(dict(bundle, flags=flags))
        prepared.append(checked)
    return dict(data, projects=prepared)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path, help="Cohort spec JSON (see templates/cohort-spec.json)")
    parser.add_argument("output_dir", type=Path, help="New output directory")
    args = parser.parse_args()
    if not os.getenv("WS_MODELS"):
        parser.error("Set WS_MODELS to a verified local model directory")
    try:
        spec_data = read_projects(args.spec)
        backend = EvidenceRoles(provisioned(Path(os.environ["WS_MODELS"])))
        try:
            metrics = run_cohort(
                spec_data,
                backend,
                args.output_dir,
                base_dir=args.spec.resolve().parent,
                runner_path=Path(__file__).resolve(),
            )
        finally:
            backend.close()
        print({k: v for k, v in metrics.items() if k not in ("bias", "decisions")})
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error("Held for review. " + str(exc))


if __name__ == "__main__":
    main()
