"""CLI for explicit human-review clearance (scorer.py -> event.py). Advisory only."""
import argparse
import json
from pathlib import Path

from engine.aggregation import require
from ws78.clearance import clear_run


def _read(path):
    def unique(pairs):
        require(len(pairs) == len(dict(pairs)), "Duplicate key in input")
        return dict(pairs)

    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="Existing advisory run directory (scores.json + audit.jsonl)")
    parser.add_argument("clearance_spec", type=Path, help="Completed clearance JSON (see templates/clearance-input.json)")
    parser.add_argument("output_dir", type=Path, help="New output directory for reviewed-modules.json and audit log")
    args = parser.parse_args()
    try:
        summary, _modules = clear_run(args.run_dir, _read(args.clearance_spec), args.output_dir)
        print("Cleared:", summary["cleared_areas"], "| Held:", summary["held_areas"])
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error("Held for review. " + str(exc))


if __name__ == "__main__":
    main()
