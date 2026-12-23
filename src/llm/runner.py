"""Single-model and dual-model (API / Local HTTP / Hybrid) runner using Tier 1 evaluator."""
from __future__ import annotations

from pathlib import Path
from statistics import median, pstdev
from typing import Protocol

from engine.content import canonical, compare, digest, file_hash, screen
from engine.evaluator import make_response, request, validate_object
from engine.pilot import save
from engine.scorer import Audit, verify

from .audit import llm_manifest
from .config import LlmConfig


class RoleReader(Protocol):
    method: str

    def read_passages(self, area: str, passages: dict[str, str]) -> dict[str, dict[str, float]]: ...


def _summarize_model(
    *,
    meta: dict[str, object],
    area: str,
    req: dict,
    reader: RoleReader,
    runs_per_model: int,
    audit: Audit,
    team: str,
) -> dict[str, object]:
    passages = {k: req["evidence"][k]["text"] for k in req["primary"]}
    scores: list[int] = []
    valid_runs: list[dict[str, object]] = []
    for run_idx in range(1, runs_per_model + 1):
        try:
            readings = reader.read_passages(area, passages)
            obj = make_response(req, readings)
            checked = validate_object(canonical_roundtrip(obj), req)
        except Exception as exc:
            audit("rejected", team=team, area=area, model=meta["id"], run=run_idx, error=type(exc).__name__)
            return {"meta": meta, "score": None, "status": "review", "flags": ["failed_or_invalid_response"], "runs": valid_runs}
        if checked is None:
            audit("abstained", team=team, area=area, model=meta["id"], run=run_idx)
            return {"meta": meta, "score": None, "status": "review", "flags": ["model_abstained"], "runs": valid_runs}
        audit("accepted", team=team, area=area, model=meta["id"], run=run_idx, validated=checked)
        scores.append(checked["score"])
        valid_runs.append({"run": run_idx, **checked})
    return {
        "meta": meta,
        "score": median(scores),
        "sd": pstdev(scores) if len(scores) > 1 else 0.0,
        "status": "advisory",
        "flags": [],
        "runs": valid_runs,
    }


def canonical_roundtrip(obj: dict) -> dict:
    import json

    return json.loads(canonical(obj))


def run_bundle(
    bundle: dict,
    destination: Path,
    *,
    mode: str,
    readers: list[tuple[dict[str, object], RoleReader]],
    cfg: LlmConfig,
    input_path: Path | None = None,
) -> dict[str, object]:
    """Run 1 or 2 independent readers over a blind bundle into a fresh `runs/llm-*` folder."""
    if not readers or len(readers) > 2:
        raise ValueError("Provide 1 or 2 readers")
    if mode in {"api", "hybrid"} and not cfg.allow_external_api:
        raise PermissionError("External API calls disabled (set KAIROS_ALLOW_EXTERNAL_API=1)")

    team = bundle["team"]
    evidence = bundle["evidence"]
    claims = compare(bundle["claims"], evidence)
    upstream = set(bundle.get("flags", []))
    disagreement = bundle.get("disagreement_limit")

    destination.mkdir(parents=True, exist_ok=False)
    manifest = llm_manifest(
        mode=mode,
        models=[m for m, _ in readers],
        runs_per_model=cfg.runs_per_model,
        input_path=input_path,
        policy={"disagreement_limit": disagreement, "allow_external_api": cfg.allow_external_api},
    )
    lock_path = destination / "llm.lock.json"
    lock_path.write_text(canonical(manifest), encoding="utf-8", newline="\n")
    lock_hash = digest(manifest)
    audit = Audit(destination / "audit.jsonl", lock_hash)

    # Mandatory pre-inference injection gate BEFORE any outbound HTTP call.
    inj_flags = sorted(upstream | set(screen(evidence)))
    audit("input", bundle=digest(bundle), claims=claims, flags=inj_flags)

    decisions: dict[str, dict[str, object]] = {}
    for area in ("idea", "pitch"):
        if any("injection" in f.lower() for f in inj_flags):
            row: dict[str, object] = {
                "team": team,
                "area": area,
                "score": None,
                "eligible_score": None,
                "status": "review",
                "quarantined": True,
                "outbound_called": False,
                "flags": sorted(set(inj_flags + ["quarantined"])),
            }
            audit("decision", **row)
            decisions[area] = row
            continue
        req = request(area, evidence, claims, bundle.get("verified"))
        if not req["primary"] or not req["independent"]:
            row = {
                "team": team,
                "area": area,
                "score": None,
                "eligible_score": None,
                "status": "review",
                "flags": sorted(set(inj_flags + ["insufficient_evidence"])),
            }
            audit("decision", **row)
            decisions[area] = row
            continue
        if not req["claims"]:
            row = {
                "team": team,
                "area": area,
                "score": None,
                "eligible_score": None,
                "status": "review",
                "flags": sorted(set(inj_flags + ["claims_not_checked"])),
            }
            audit("decision", **row)
            decisions[area] = row
            continue

        model_rows = [
            _summarize_model(
                meta=meta,
                area=area,
                req=req,
                reader=reader,
                runs_per_model=cfg.runs_per_model,
                audit=audit,
                team=team,
            )
            for meta, reader in readers
        ]
        centers = {str(r["meta"]["id"]): r["score"] for r in model_rows if r["score"] is not None}
        flags = set(inj_flags)
        flags.add("disagreement_policy_pending" if disagreement is None else "policy_supplied")
        if len(model_rows) == 1:
            flags.add("single_model_only")
        if any(not bool(m.get("api_parity")) for m, _ in readers):
            flags.add("api_parity_false")
        if mode == "hybrid":
            flags.add("mixed_backend")
        if any(c["review"] for c in claims):
            flags.add("claim_review")
        for r in model_rows:
            flags.update(r["flags"])
        gap = (max(centers.values()) - min(centers.values())) if len(centers) >= 2 else None
        if gap is not None and gap > 0:
            flags.add("different_model_medians")
        if disagreement is not None and gap is not None and gap > disagreement:
            flags.add("model_disagreement")
        row = {
            "team": team,
            "area": area,
            "score": median(centers.values()) if centers else None,
            "eligible_score": None,
            "centers": centers,
            "model_gap": gap,
            "status": "review",
            "quarantined": False,
            "outbound_called": mode in {"api", "hybrid"},
            "api_parity": manifest["api_parity"],
            "flags": sorted(flags),
            "models": model_rows,
        }
        audit("decision", **row)
        decisions[area] = row

    save(destination / "claims.json", claims)
    save(destination / "scores.json", decisions)
    audit("exports", outputs={n: file_hash(destination / n) for n in ("claims.json", "scores.json")})
    records = verify(destination / "audit.jsonl", lock_hash, audit.head)
    summary = {
        "event_status": "HOLD",
        "mode": mode,
        "api_parity": manifest["api_parity"],
        "freeze": lock_hash,
        "head": audit.head,
        "verified_records": len(records),
        "event_ranking": None,
    }
    save(destination / "summary.json", summary)
    return {"summary": summary, "decisions": decisions}
