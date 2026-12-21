"""Six-call scoring, independent validation, retries and replayable logs."""
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
from statistics import median, pstdev
import json
import math
import platform
import re
import time
from .content import canonical, digest, file_hash, screen
from .rubric import instructions, RUBRIC

AREAS = ("codebase", "architecture", "security", "performance", "design", "idea", "pitch")
SUGGESTED = dict(zip(AREAS, (20, 15, 15, 10, 10, 20, 10)))
from .reader import Local, CONFIG, EXAMPLES, TASK, parts
from .evaluator import request, make_response, validate_object, SCHEMA, ABSTAIN

def parse_json(raw):
    def unique(pairs):
        if len(pairs) != len(dict(pairs)):
            raise ValueError("Duplicate key")
        return dict(pairs)
    def bad(value):
        raise ValueError("Nonfinite JSON")
    if not isinstance(raw, str) or len(raw) > 1000000:
        raise ValueError("Invalid JSON envelope")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=bad)


def validate(raw, req):
    return validate_object(parse_json(raw),req)


def manifest(models, policy):
    tools = {"python": platform.python_version()}
    for pkg in ("llama-cpp-python", "faster-whisper", "ctranslate2", "av", "pypdf",
                "onnxruntime", "tokenizers", "numpy", "jsonschema", "ipykernel", "nbclient"):
        try:
            tools[pkg] = version(pkg)
        except PackageNotFoundError:
            tools[pkg] = None
    return {"engines": models, "tools": tools, "settings": CONFIG.copy(), "schema": SCHEMA,
            "prompts": {a: instructions(a) for a in ("idea","pitch")},
            "role_examples": EXAMPLES, "role_task": TASK,
            "templates": {m:{a:parts(a,m) for a in ("idea","pitch")} for m in ("qwen3","smollm2")},
            "rubric": json.loads(canonical(RUBRIC)), "policy": policy,
            "source": {p.name: file_hash(p) for p in sorted(Path(__file__).parent.glob("*.py"))}}


def freeze(path, spec):
    """Create once. Require an exact re-match on subsequent use."""
    path = Path(path)
    mark = digest(spec)
    if path.exists():
        if path.read_text(encoding="utf8") != canonical(spec):
            raise ValueError("Frozen configuration differs")
    else:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(canonical(spec))
    return mark


class Audit:
    def __init__(self, path, lock):
        self.path, self.lock = Path(path), lock
        # One writer per log. Never overwrite a previous run.
        self.path.touch(exist_ok=False)
        self.head, self.n = "0"*64, 0

    def __call__(self, event, **values):
        self.n += 1
        record = dict(seq=self.n, at=datetime.now(timezone.utc).isoformat(),
                      lock=self.lock, previous=self.head, event=event, **values)
        self.head = digest(record)
        with self.path.open("a", encoding="utf8") as f:
            f.write(canonical({**record, "hash": self.head})+"\n")


def verify(path, lock, expected_head):
    prev, rows = "0"*64, []
    for i, line in enumerate(Path(path).read_text(encoding="utf8").splitlines(), 1):
        row = json.loads(line)
        sig = row.pop("hash")
        if row["lock"] != lock or row["seq"] != i or row["previous"] != prev or digest(row) != sig:
            raise ValueError("Audit mismatch")
        prev = sig
        rows.append(row)
    if not rows or prev != expected_head:
        raise ValueError("Incomplete or changed audit")
    return rows


def summarize(valid, models, disagreement):
    if len(models) != 2 or len(set(models.values())) != 2:
        raise ValueError("Need two distinct models")
    if Counter((r["model"], r["run"]) for r in valid) != Counter(
            (m, i) for m in models for i in range(1,4)):
        raise ValueError("Exactly three valid results per model required")
    scores = [r["score"] for r in valid]
    by_model = {m: [r["score"] for r in valid if r["model"] == m] for m in models}
    centers = {m: median(v) for m,v in by_model.items()}
    gap = max(centers.values()) - min(centers.values())
    if disagreement is not None and (type(disagreement) not in (int,float) or not 0 <= disagreement <= 4):
        raise ValueError("Use an explicit 0-4 threshold")
    flags = ["different_model_medians"] if gap else []
    if disagreement is None:
        flags.append("disagreement_policy_pending")
    elif gap > disagreement:
        flags.append("model_disagreement")
    if any(pstdev(v) > 0.5 for v in by_model.values()):
        flags.append("unstable_runs")
    if any(r["confidence"] == "low" for r in valid):
        flags.append("low_confidence")
    return dict(score=median(scores), centers=centers, model_gap=gap,
                sd={m: pstdev(v) for m,v in by_model.items()}, flags=flags)


def score(team, area, evidence, comparisons, backend, log, *, disagreement,
          upstream=(), verified=None, attempts=3, sleep=time.sleep):
    """No partial median. A held result is never a final decision."""
    if not re.fullmatch(r"Team #[0-9]{3}",team):
        raise ValueError("Use a blind team ID")
    if len(backend.models) != 2 or len(set(backend.models.values())) != 2:
        raise ValueError("Two distinct model versions are required")
    if type(attempts) is not int or attempts < 1:
        raise ValueError("Invalid retry budget")
    flags = sorted(set(upstream) | set(screen(evidence)))
    if any(re.search(r"\b(?:AI|blockchain)\b",row["text"],re.I) for row in evidence.values()
           if row["kind"] in ("slide","transcript","readme") and not any(c["status"]=="supported"
                and c["quote"] in row["text"] and re.search(r"\b(?:AI|blockchain)\b",c["quote"],re.I)
                for c in comparisons)):
        flags.append("check_buzzword")
    def finish(result):
        row = dict(team=team, area=area, **result)
        log("decision", **row)
        return row
    def hold(code):
        return finish(dict(score=None, eligible_score=None, status="review", flags=sorted(set(flags+[code]))))
    if any("injection" in x.lower() for x in flags):
        return hold("quarantined")
    req = request(area,evidence,comparisons,verified)
    if not req["primary"] or not req["independent"]:
        return hold("insufficient_evidence")
    if not req["claims"]:
        return hold("claims_not_checked")
    if any(c["review"] for c in comparisons):
        flags.append("claim_review")
    log("prompt", team=team, area=area, request=req, schema=SCHEMA,
        models=backend.models, disagreement=disagreement,
        attempts=attempts, comparisons=comparisons)
    valid = []
    for m in backend.models:
        for run in range(1,4):
            for attempt in range(1,attempts+1):
                key = dict(team=team, area=area, model=m, version=backend.models[m],
                           run=run, attempt=attempt, request_hash=digest(req))
                raw = None
                try:
                    raw, usage = backend(m, run, req)
                    out = validate(raw, req)
                except (ValueError, KeyError, TypeError, TimeoutError, ConnectionError,
                        RuntimeError, OverflowError, OSError, RecursionError) as exc:
                    log("rejected", **key, error=type(exc).__name__,
                        output_hash=digest(str(raw)) if raw is not None else None)
                    if attempt == attempts or isinstance(exc, OverflowError):
                        return hold("failed_or_invalid_response")
                    sleep(2**(attempt-1))
                    continue
                if out is None:
                    log("abstained", **key, raw=raw, usage=usage)
                    return hold("model_abstained")
                log("accepted", **key, raw=raw, usage=usage, validated=out)
                valid.append(dict(model=m,run=run,**out))
                break
    stats = summarize(valid,backend.models,disagreement)
    if any("Check the sequence" in r["justification"] for r in valid):
        flags.append("review_narrative_sequence")
    if verified and any(r["score"]<=2 for r in valid) and ("baseline" in verified or "exception" in verified):
        flags.append("review_missing_role_against_verified_finding")
    stats["flags"] = sorted(set(stats["flags"] + flags))
    stats["citations"]=sorted(set(k for r in valid for k in r["citations"]))
    stats["justification"]="Median of six validated readings. "+ " ".join(dict.fromkeys(r["justification"] for r in valid))
    stats["confidence"]="low" if any(r["confidence"]=="low" for r in valid) else "medium"
    return finish(dict(status="review" if stats["flags"] else "advisory",
                       eligible_score=None if stats["flags"] else stats["score"],
                       runs=valid, **stats))

