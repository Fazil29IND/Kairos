"""Human-review clearance workflow bridging scorer.py -> event.py.

Never mutates raw model runs, flags, or original audit logs. Writes an
immutable hash-chained clearance log and reviewed module records that satisfy
engine.event.evaluate() only after explicit human sign-off.
"""
from datetime import datetime, timezone
from pathlib import Path
import json
import re

from engine.aggregation import require, number
from engine.content import digest, file_hash
from engine.scorer import Audit, verify

ALLOWED_DECISIONS = {"approve", "override", "hold"}
ALLOWED_CONFIDENCE = {"low", "medium", "high"}
INJECTION_CLEARANCE_REQUIRED = "injection"


def _reviewer_id(value):
    require(
        isinstance(value, str) and re.fullmatch(r"(?:J|R)[0-9]{3}", value),
        "Blind reviewer ID required (JNNN or RNNN; confirm policy D18 before event use)",
    )


def _load_json(path):
    def unique(pairs):
        require(len(pairs) == len(dict(pairs)), f"Duplicate JSON key in {Path(path).name}")
        return dict(pairs)

    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def _verify_source_run(run_dir):
    run_dir = Path(run_dir)
    summary = _load_json(run_dir / "summary.json")
    scores = _load_json(run_dir / "scores.json")
    lock_path = run_dir / "review.lock.json"
    if not lock_path.is_file():
        lock_path = run_dir / "pilot.lock.json"
    require(lock_path.is_file(), "Missing review.lock.json or pilot.lock.json in run directory")
    lock = _load_json(lock_path)
    expected_freeze = summary["freeze"]
    require(digest(lock) == expected_freeze, "Source lock digest does not match summary freeze")
    rows = verify(run_dir / "audit.jsonl", expected_freeze, summary["head"])
    require(set(scores)=={"idea","pitch"}, "Missing or unexpected score areas")
    for area, score in scores.items():
        decisions=[r for r in rows if r["event"]=="decision" and r.get("area")==area]
        require(bool(decisions),"No audited decision")
        logged={k:v for k,v in decisions[-1].items() if k not in
                ("seq","at","previous","lock","event")}
        require(digest(logged)==digest(score),"Decision file differs from audited score")
    require(len({s["team"] for s in scores.values()})==1,"Inconsistent team IDs")
    if rows[-1]["event"]=="exports":
        for name in ("coverage.json","scores.json","claims.json","review-queue.json"):
            require(file_hash(run_dir/name)==rows[-1]["outputs"][name],"Changed review export")
    evidence = {}
    for row in rows:
        if row.get("event") == "accepted":
            for item in row.get("validated", {}).get("resolved", []):
                evidence[item["id"]] = {k: item[k] for k in ("kind", "where", "text")}
        elif row.get("event") == "prompt":
            for key, val in row.get("request", {}).get("evidence", {}).items():
                evidence[key] = val
    return summary, lock, scores, evidence


def clear_run(run_dir, clearance_spec, out_dir):
    """Apply explicit human clearance decisions without modifying raw model records."""
    summary, _lock, scores, evidence = _verify_source_run(run_dir)
    reviewer = clearance_spec.get("reviewer")
    _reviewer_id(reviewer)
    authority_ref = clearance_spec.get("authority_ref")
    require(
        isinstance(authority_ref, str) and authority_ref.strip(),
        "Non-empty authority_ref required (policy D18)",
    )
    decisions = clearance_spec.get("decisions")
    require(isinstance(decisions, dict) and set(decisions) == set(scores),
            "Provide an explicit clearance decision for every scored area")

    out_dir = Path(out_dir)
    out_dir.mkdir(exist_ok=False, parents=True)
    log_lock = digest({
        "source_freeze": summary["freeze"],
        "source_head": summary["head"],
        "reviewer": reviewer,
        "authority_ref": authority_ref,
        "clearance_spec": clearance_spec,
    })
    audit = Audit(out_dir / "clearance-audit.jsonl", log_lock)
    audit(
        "clearance_input",
        source_dir=str(Path(run_dir).resolve()),
        source_freeze=summary["freeze"],
        source_head=summary["head"],
        scores_sha256=file_hash(Path(run_dir) / "scores.json"),
        reviewer=reviewer,
        authority_ref=authority_ref,
    )

    reviewed_modules = {}
    held_areas = []
    for area in sorted(scores):
        raw = scores[area]
        entry = decisions[area]
        require(isinstance(entry, dict), f"Invalid decision object for {area}")
        decision = entry.get("decision")
        require(decision in ALLOWED_DECISIONS, f"Invalid decision '{decision}' for {area}")
        rationale = entry.get("justification")
        require(isinstance(rationale, str) and rationale.strip(),
                f"Written reviewer justification required for {area}")
        flags = list(raw.get("flags", []))
        has_injection = any(INJECTION_CLEARANCE_REQUIRED in f.lower() for f in flags) or "quarantined" in flags

        if decision == "hold":
            held_areas.append(area)
            record = {
                "area": area,
                "team": raw.get("team"),
                "status": "review",
                "score": None,
                "justification": rationale.strip(),
                "citations": list(raw.get("citations", [])),
                "confidence": raw.get("confidence"),
                "reviewer": reviewer,
                "authority_ref": authority_ref.strip(),
                "decision": "hold",
                "reviewed_at": datetime.now(timezone.utc).isoformat(),
                "raw_score": raw.get("score"),
                "raw_status": raw.get("status"),
                "model_centers": raw.get("centers"),
                "model_gap": raw.get("model_gap"),
                "flags": flags,
            }
            reviewed_modules[area] = record
            audit("area_held", area=area, record=record)
            continue

        if has_injection:
            ws5_cleared = entry.get("injection_cleared_by_ws5") is True
            ws5_ref = entry.get("ws5_clearance_ref")
            require(
                ws5_cleared and isinstance(ws5_ref, str) and ws5_ref.strip(),
                f"Area '{area}' has injection/quarantine flags; WS5 clearance and ws5_clearance_ref required",
            )

        confidence = entry.get("confidence")
        require(confidence in ALLOWED_CONFIDENCE, f"Explicit confidence required for {area}")
        citations = entry.get("citations")
        require(
            isinstance(citations, list) and citations
            and all(isinstance(c, str) and c in evidence for c in citations),
            f"Valid resolved citations required for {area}",
        )
        # Preserve unique citation order.
        citations = list(dict.fromkeys(citations))

        if decision == "approve":
            raw_score = raw.get("score")
            require(raw_score is not None and number(raw_score, 1, 5),
                    f"Cannot approve '{area}' without a numeric raw score")
            final_score = raw_score
            if "score" in entry and entry["score"] is not None:
                require(entry["score"] == raw_score,
                        f"Approve score must equal raw score for {area}; use 'override' to change it")
        else:
            final_score = entry.get("score")
            require(number(final_score, 1, 5),
                    f"Override for '{area}' requires an explicit 1-5 score")

        record = {
            "status": "reviewed",
            "score": final_score,
            "justification": rationale.strip(),
            "citations": citations,
            "confidence": confidence,
            "reviewer": reviewer,
            "authority_ref": authority_ref.strip(),
            "decision": decision,
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "source_freeze": summary["freeze"],
            "source_head": summary["head"],
            "raw_score": raw.get("score"),
            "raw_status": raw.get("status"),
            "model_centers": raw.get("centers"),
            "model_gap": raw.get("model_gap"),
            "raw_flags": flags,
        }
        reviewed_modules[area] = record
        audit("area_cleared", area=area, decision=decision, score=final_score, raw_score=raw.get("score"))

    out_summary = {
        "clearance_lock": log_lock,
        "clearance_head": audit.head,
        "source_freeze": summary["freeze"],
        "source_head": summary["head"],
        "reviewer": reviewer,
        "authority_ref": authority_ref.strip(),
        "cleared_areas": sorted(a for a, r in reviewed_modules.items() if r["status"] == "reviewed"),
        "held_areas": sorted(held_areas),
        "ready_for_event_blend": not held_areas,
        "note": "All seven reviewed modules and approved policy are still required for engine.event.evaluate().",
    }
    audit("clearance_complete", summary=out_summary)
    verify(out_dir / "clearance-audit.jsonl", log_lock, audit.head)

    (out_dir / "reviewed-modules.json").write_text(
        json.dumps({"evidence": evidence, "modules": reviewed_modules}, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (out_dir / "clearance-summary.json").write_text(
        json.dumps({**out_summary, "clearance_head": audit.head}, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return out_summary, reviewed_modules
