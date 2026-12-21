"""T8.4 cross-workstream audit-manifest aggregator.

Combines WS7/WS8 freeze/head verification with peer module tool versions and
digests (WS4/WS5/WS6) without assuming any external module is complete.
"""
from datetime import datetime, timezone
from pathlib import Path
import json

from engine.aggregation import require
from engine.content import digest, file_hash
from engine.scorer import AREAS, verify


def _load_json(path):
    def unique(pairs):
        require(len(pairs) == len(dict(pairs)), f"Duplicate JSON key in {Path(path).name}")
        return dict(pairs)

    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def aggregate_manifests(spec, out_path):
    """Build a release manifest across all 7 areas and verify local WS7/WS8 audit chains."""
    event_id = spec.get("event_id")
    require(isinstance(event_id, str) and event_id.strip(), "Non-empty event_id required")
    modules = spec.get("modules")
    require(isinstance(modules, dict) and set(modules) == set(AREAS),
            "Manifest spec must include all seven area keys")

    verified_areas = []
    pending_areas = []
    module_records = {}

    for area in AREAS:
        entry = modules[area]
        if entry is None:
            pending_areas.append(area)
            module_records[area] = {"status": "pending"}
            continue
        require(isinstance(entry, dict), f"Invalid manifest entry for {area}")
        status = entry.get("status", "pending")
        record = {
            "status": status,
            "tool_versions": entry.get("tool_versions"),
            "config_sha256": entry.get("config_sha256"),
            "audit_head": entry.get("audit_head"),
            "artifact_uri": entry.get("artifact_uri"),
            "chain_verified": False,
        }
        run_dir = entry.get("local_run_dir")
        if run_dir:
            rd = Path(run_dir)
            summary = _load_json(rd / "summary.json")
            lock_path = rd / "review.lock.json"
            if not lock_path.is_file():
                lock_path = rd / "pilot.lock.json"
            lock = _load_json(lock_path)
            require(digest(lock) == summary["freeze"], f"Freeze mismatch for {area}")
            verify(rd / "audit.jsonl", summary["freeze"], summary["head"])
            record["audit_head"] = summary["head"]
            record["config_sha256"] = summary["freeze"]
            record["tool_versions"] = lock.get("tools")
            record["chain_verified"] = True

        complete = (
            status == "frozen"
            and bool(record["tool_versions"])
            and isinstance(record["config_sha256"], str) and bool(record["config_sha256"].strip())
            and isinstance(record["audit_head"], str) and bool(record["audit_head"].strip())
        )
        if complete:
            verified_areas.append(area)
        else:
            pending_areas.append(area)
        module_records[area] = record

    external_storage_verified = spec.get("external_storage_verified") is True
    independent_head_copy = spec.get("independent_head_copy") is True
    organizer_freeze_approved = spec.get("organizer_freeze_approved") is True

    manifest_obj = {
        "event_id": event_id.strip(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "modules": module_records,
        "frozen_areas": sorted(verified_areas),
        "pending_areas": sorted(pending_areas),
        "external_storage_verified": external_storage_verified,
        "independent_head_copy": independent_head_copy,
        "organizer_freeze_approved": organizer_freeze_approved,
        "event_freeze_ready": (
            not pending_areas
            and external_storage_verified
            and independent_head_copy
            and organizer_freeze_approved
        ),
    }
    manifest_obj["manifest_sha256"] = digest(manifest_obj)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("x", encoding="utf-8") as fh:
        fh.write(json.dumps(manifest_obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
    return manifest_obj
