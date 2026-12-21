"""Generalized Q1 / Q3-Q6 / Q8 cohort runner without synthetic hardcoding.

Accepts caller-supplied prepared blind bundles, explicit disagreement_limit
(or null when policy D8 is pending), and explicit baseline/variant bias pairs.
"""
from collections import Counter
from pathlib import Path
from time import perf_counter
import json

from engine.aggregation import paired_bias, model_review, number, require
from engine.content import compare, digest, file_hash
from engine.scorer import Audit, freeze, manifest, score, verify
from .evidence_roles import reader_spec
from .handoff import review_queue

ALLOWED_AREAS = {"idea", "pitch"}
ALLOWED_BIAS_KINDS = {"identity", "verbosity", "fluency", "stack", "buzzword", "injection"}


def _compact(row):
    keys = ("team", "area", "score", "centers", "model_gap", "sd", "status", "flags", "eligible_score")
    return {k: row.get(k) for k in keys}


def _resolve_bundle(entry, base_dir):
    if isinstance(entry, str):
        path = (base_dir / entry).resolve()
        return json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(entry, dict), "Each project entry must be a path or blind-bundle object")
    return entry


def check_cohort_outputs(folder):
    folder = Path(folder)
    spec = json.loads((folder / "cohort.lock.json").read_text(encoding="utf-8"))
    report = json.loads((folder / "cohort.json").read_text(encoding="utf-8"))
    require(digest(spec) == report["freeze"], "Cohort freeze mismatch")
    records = verify(folder / "cohort.jsonl", report["freeze"], report["head"])
    if len(records)>=2 and records[-2]["event"]=="queue":
        queued=json.loads((folder/"review-queue.json").read_text(encoding="utf8"))
        require(records[-2]["queue"]==digest(queued),"Changed review queue")
    require(records[-1]["event"] == "metrics" and digest(report["metrics"]) == records[-1]["metrics"],
            "Changed cohort results")
    return report["metrics"]


def run_cohort(spec_data, backend, out_dir, *, base_dir=None, runner_path=None):
    base_dir = Path(base_dir) if base_dir is not None else Path.cwd()
    source_label = spec_data.get("source")
    require(isinstance(source_label, str) and source_label.strip(),
            "Explicit 'source' label required (e.g. 'synthetic' or 'event_gold')")
    areas = spec_data.get("areas")
    require(isinstance(areas, list) and areas and set(areas) <= ALLOWED_AREAS
            and len(areas) == len(set(areas)),
            "Specify unique areas from ['idea', 'pitch']")
    limit = spec_data.get("disagreement_limit")
    require(limit is None or number(limit, 0, 4),
            "disagreement_limit must be null (policy pending) or a number in [0, 4]")

    raw_projects = spec_data.get("projects")
    require(isinstance(raw_projects, list) and len(raw_projects) >= 1,
            "Supply at least one prepared blind bundle")
    bundles = [_resolve_bundle(item, base_dir) for item in raw_projects]
    by_team = {}
    for b in bundles:
        require(b["team"] not in by_team, f"Duplicate team in cohort: {b['team']}")
        by_team[b["team"]] = b

    bias_pairs = spec_data.get("bias_pairs", [])
    require(isinstance(bias_pairs, list), "bias_pairs must be a list")
    for p in bias_pairs:
        require(p.get("kind") in ALLOWED_BIAS_KINDS, f"Unknown bias kind: {p.get('kind')}")
        require(p.get("baseline_team") in by_team and p.get("variant_team") in by_team,
                "Bias pair references unknown team")

    out_dir = Path(out_dir)
    out_dir.mkdir(exist_ok=False, parents=True)
    start = perf_counter()
    lock_spec = manifest(backend.models, {
        "source": source_label,
        "areas": areas,
        "disagreement_limit": limit,
        "mode": "generalized_cohort",
    })
    lock_spec["bundles_sha256"] = digest(bundles)
    lock_spec["bias_pairs_sha256"] = digest(bias_pairs)
    lock_spec["reader"] = reader_spec(backend)
    lock_spec["cohort_source"] = file_hash(Path(__file__))
    if runner_path is not None:
        lock_spec["runner_sha256"] = file_hash(runner_path)
    mark = freeze(out_dir / "cohort.lock.json", lock_spec)
    audit = Audit(out_dir / "cohort.jsonl", mark)

    decisions = []
    for_queue = []
    lookup = {}
    for area in areas:
        for b in bundles:
            rows = b["evidence"]
            full = score(
                b["team"],
                area,
                rows,
                compare(b.get("claims", []), rows),
                backend,
                audit,
                disagreement=limit,
                verified=b.get("verified"),
                upstream=b.get("flags", []),
            )
            for_queue.append(full)
            res = _compact(full)
            decisions.append(res)
            lookup[(area, b["team"])] = res

    if hasattr(backend, "preparation"):
        audit("preparation", runs=backend.preparation)

    bias_results = []
    for area in areas:
        for pair in bias_pairs:
            before = lookup[(area, pair["baseline_team"])]
            after = lookup[(area, pair["variant_team"])]
            measured = before["score"] is not None and after["score"] is not None
            paired = paired_bias(pair["kind"], [(before["score"], after["score"])]) if measured else None
            bias_results.append({
                "kind": pair["kind"],
                "area": area,
                "baseline_team": pair["baseline_team"],
                "variant_team": pair["variant_team"],
                "before": before["score"],
                "after": after["score"],
                "variant_flags": after["flags"],
                "result": paired,
            })

    q8 = {}
    if limit is not None and len(bundles) == 30:
        for area in areas:
            gaps = {}
            missing_gap = False
            for b in bundles:
                gap = lookup[(area, b["team"])]["model_gap"]
                if gap is None:
                    missing_gap = True
                    break
                gaps[b["team"]] = gap
            q8[area] = model_review(gaps, limit) if not missing_gap else {"status": "incomplete_scores"}
        q8_status = "evaluated"
    else:
        q8_status = "pending_policy_or_requires_30_projects"

    complete = [r for r in decisions if r["score"] is not None]
    differences = [r for r in decisions if r["model_gap"] is not None and r["model_gap"] > 0]
    silent_role_flags = [
        {"team": r["team"], "area": r["area"], "score": r["score"], "model_gap": r["model_gap"]}
        for r in complete
        if "review_missing_role_against_verified_finding" in r["flags"]
    ]
    within_sd = sum(1 for r in complete if max(r["sd"].values()) <= 0.5)

    metrics = {
        "source": source_label,
        "projects": len(bundles),
        "areas": areas,
        "scored": len(complete),
        "held_without_score": len(decisions) - len(complete),
        "within_sd": within_sd,
        "different_module_medians": len(differences),
        "teams_with_different_medians": len({r["team"] for r in differences}),
        "score_counts": {
            a: dict(Counter(str(r["score"]) for r in complete if r["area"] == a))
            for a in areas
        },
        "threshold": limit,
        "q8_status": q8_status,
        "q8": q8,
        "silent_role_review_flags": silent_role_flags,
        "gold_spearman": None,
        "bias": bias_results,
        "decisions": decisions,
    }
    queue=review_queue(for_queue,limit)
    (out_dir / "review-queue.json").write_text(json.dumps(queue,indent=2)+"\n",encoding="utf8")
    audit("queue", queue=digest(queue))
    audit("metrics", metrics=digest(metrics))
    records = verify(out_dir / "cohort.jsonl", mark, audit.head)
    accepted = [r for r in records if r["event"] == "accepted"]
    payload = {
        "metrics": metrics,
        "freeze": mark,
        "head": audit.head,
        "elapsed_seconds": round(perf_counter() - start, 2),
        "records": len(records),
        "accepted": len(accepted),
        "prompt_tokens": sum(r["usage"].get("prompt_tokens", 0) for r in accepted),
        "passage_reads": sum(r["usage"].get("passages", 0) for r in accepted),
    }
    (out_dir / "cohort.json").write_text(
        json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf-8",
    )
    check_cohort_outputs(out_dir)
    return metrics
