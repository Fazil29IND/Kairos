"""Reproduce and verify a local WS7/WS8 engineering exercise without event decisions."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from statistics import median, pstdev
from time import perf_counter
import json
import os
import shutil
import subprocess
import sys
from engine.aggregation import require, model_review, normalize, combine, paired_bias
from engine.scorer import verify, AREAS, SUGGESTED, manifest, Local
from engine.pilot import provisioned, load, save, MODEL_SHA
from engine.controls import casebook
from engine.content import file_hash,digest
from .paired import Paired
from .evidence_roles import EvidenceRoles
from .diagnostics import comparison as audit_comparison
from .variations import build_variations
from .cohort import check_cohort_outputs, run_cohort
from .clearance import _verify_source_run
from .trials import stress, planted_claims, injections, bad_inputs
from .handoff import review_queue


def make_dataset(root,target):
    """Explicitly synthetic. Each model and each passage is reevaluated in both conditions."""
    from prepare_submission import prepare
    from review_bundle import run
    target.mkdir(parents=True,exist_ok=False)
    source=target/"input"
    source.mkdir()
    for n in ("deck.pdf","pitch.wav","references.json"):
        shutil.copyfile(root/"data/pilot_fixture"/n,source/n)
    shutil.copyfile(root/"templates/submission-example.json",source/"submission.json")
    models=root/"models"
    example=prepare(source,target/"prepared",models)
    cases={"source":"Synthetic 30-project regression. No judge labels.","areas":["idea","pitch"],
           "disagreement_limit":None,"projects":list(casebook())}
    save(target/"cohort-spec.json",cases)
    variants,checks=build_variations()
    (target/"variants").mkdir()
    save(target/"variants/variants.json",variants)
    save(target/"variants/stack-check.json",checks)
    backend=Paired(provisioned(models))
    try:
        run_cohort(variants,backend,target/"variants/results")
        run_cohort(cases,backend,target/"cohort")
        spec=manifest(MODEL_SHA,{"disagreement_limit":None,"mode":"advisory review"})
        spec.update(input_sha256=file_hash(target/"prepared/blind-bundle.json"),
                    runner_sha256=file_hash(Path(__file__)))
        run(example,target/"review",backend,spec)
    finally:
        backend.close()


def check_reader(lock):
    reader=lock["reader"]
    if reader["name"]=="evidence-roles-v3":
        require(reader["source_sha256"]==file_hash(Path(__file__).with_name("evidence_roles.py")),
                "Evidence role implementation changed")
        return EvidenceRoles
    require(reader["name"]=="paired-idea-v2","Unknown scoring reader")
    require(reader["resolver_sha256"]==file_hash(Path(__file__).with_name("paired.py")),
            "Reader resolver changed")
    require(reader["source_sha256"]==file_hash(Path(__file__).with_name("grounded.py")),
            "Reader implementation changed")
    return Paired


def read_cohort(folder,bundles):
    metrics=check_cohort_outputs(folder)
    report=load(folder/"cohort.json")
    lock=load(folder/"cohort.lock.json")
    require(lock["bundles_sha256"]==digest(bundles["projects"]) and
            lock["bias_pairs_sha256"]==digest(bundles.get("bias_pairs",[])),
            "Inputs differ from frozen project or variant set")
    require(lock["engines"]=={k:MODEL_SHA[k] for k in ("qwen3","smollm2")},
            "Unrecognized model weights")
    if folder.name=="paired":
        check_reader(lock)
    records=verify(folder/"cohort.jsonl",report["freeze"],report["head"])
    if (folder/"review-queue.json").is_file():
        require(records[-2]["queue"]==digest(load(folder/"review-queue.json")),"Queue changed")
    decisions=[r for r in records if r["event"]=="decision"]
    require(len(decisions)==len(bundles["projects"])*2==len(metrics["decisions"]),"Missing decision")
    for row,small in zip(decisions,metrics["decisions"]):
        require(all(row.get(k)==v for k,v in small.items()),"Decision differs from metrics")
        require(row["eligible_score"] is None and "synthetic_only" in row["flags"],"Fixture escaped hold")
        require(all(x.get("citations") and x.get("justification") for x in row["runs"]),
                "Missing basis")
    require(len({(r["team"],r["area"]) for r in decisions})==len(decisions),"Duplicate result")
    return decisions,report,records[-1]["at"]


def matched(folder):
    spec=load(folder/"variants/variants.json")
    old,_,_=read_cohort(folder/"variants/results",spec)
    new,_,_=read_cohort(folder/"variants/paired",spec)
    versions=[{(r["team"],r["area"]):r for r in rows} for rows in (old,new)]
    results=[]
    for pair in spec["bias_pairs"]:
        for area in ("idea","pitch"):
            row=dict(scenario=pair["scenario"],kind=pair["kind"],area=area)
            for label,lookup in zip(("before","after"),versions):
                x,y=[lookup[pair[key],area] for key in ("baseline_team","variant_team")]
                rule=paired_bias(pair["kind"],[(x["score"],y["score"])])
                if pair["kind"]=="buzzword":
                    rule["meets_shift_rule"] &= "check_buzzword" in y["flags"]
                row[label]={"scores":[x["score"],y["score"]],"shift":rule["maximum"],
                            "meets":rule["meets_shift_rule"]}
            results.append(row)
    return results


def cohort_summary(folder,out):
    spec=load(folder/"cohort-spec.json")
    old,base,_=read_cohort(folder/"cohort",spec)
    new,result,at=read_cohort(folder/"paired",spec)
    require(len(spec["projects"])==30, "Q8 requires 30 projects")
    first={b["team"] for b in spec["projects"][:10]}
    repeats=[]
    for r in new:
        for model in r["centers"]:
            runs=sorted((x["run"],x["score"]) for x in r["runs"] if x["model"]==model)
            require([i for i,s in runs]==[1,2,3],"Repeat set incomplete")
            scores=[s for i,s in runs]
            require(median(scores)==r["centers"][model],"Center mismatch")
            repeats.append(dict(team=r["team"],area=r["area"],model=model,scores=scores,
                             sd=pstdev(scores),identical=len(set(scores))==1))
    save(out/"repeatability.json",repeats)
    q1=[r for r in repeats if r["team"] in first]
    require(len(q1)==40,"Missing Q1 test")
    # Median gaps are integers in 0..4. These are all possible queue partitions.
    sensitivity=[]
    for limit in range(5):
        queue=review_queue(new,limit)
        by_area={a:model_review({r["team"]:r["model_gap"] for r in new if r["area"]==a},limit)
                 for a in ("idea","pitch")}
        above=[(r["team"],r["area"]) for r in queue["rows"] if r["exceeds_limit"]]
        require(set(above)=={(t,a) for a in by_area for t in by_area[a]["queue"]},
                "Queue and measured flags differ")
        sensitivity.append(dict(example_limit=limit, flagged_areas=len(above),
            distinct_teams=len({t for t,a in above}), areas=by_area))
    save(out/"thresholds.json",dict(official_threshold=None,official_rate=None,
                                    sensitivity=sensitivity))
    save(out/"queue.json",review_queue(new,None))
    comparison=[]
    for a,b in zip(old,new):
        require((a["team"],a["area"])==(b["team"],b["area"]),"Unmatched scores")
        if b["area"]=="pitch" and "reader" not in load(folder/"cohort/cohort.lock.json"):
            require(a["centers"]==b["centers"],"Unintended pitch change")
        if a["centers"]!=b["centers"]:
            comparison.append({"team":b["team"],"area":b["area"],"before":a["centers"],
                               "after":b["centers"],"citations":b["citations"]})
    save(out/"model-changes.json",comparison)
    save(out/"week-later-baseline.json",{"source_head":result["head"],"source_freeze":result["freeze"],
         "source_time":at,"earliest_utc":(datetime.fromisoformat(at)+timedelta(days=7)).isoformat(),
         "teams":sorted(first),"tolerance":None,"completed":False})
    checked=audit_comparison(folder/"cohort",folder/"paired",out)
    return dict(projects=30,comparisons=len(new),q1_triples=len(q1),
        cases_resolved=checked["resolved"],new_disagreements=checked["new_disagreements"],
        changed_agreements=checked["changed_agreements"],
        q1_max_sd=max(r["sd"] for r in q1),q1_all_identical=all(r["identical"] for r in q1),
        stable_triples=sum(r["identical"] for r in repeats),total_triples=len(repeats),
        before_unequal=base["metrics"]["different_module_medians"],
        after_unequal=result["metrics"]["different_module_medians"],
        teams_unequal=result["metrics"]["teams_with_different_medians"],
        changed=len(comparison),accepted=result["accepted"],prompt_tokens=result["prompt_tokens"],
        original_hold_flags=sum("review_missing_role_against_verified_finding" in r["flags"] for r in old),
        current_hold_flags=sum("review_missing_role_against_verified_finding" in r["flags"] for r in new))


def local_checks(root,out):
    suite=subprocess.run([sys.executable,"-B","-m","unittest","discover","-s","tests","-v"],
                         cwd=root,text=True,capture_output=True,encoding="utf8")
    tests=suite.stdout+suite.stderr
    (out/"tests.log").write_text(tests,encoding="utf8")
    require(suite.returncode==0 and "OK" in tests,"Automated tests failed. See tests.log")
    controls={f"Team #{i:03}":dict.fromkeys(AREAS,3) for i in [1,2]}
    controls["Team #001"]["idea"]=1
    controls["Team #002"]["idea"]=5
    totals=[v["total"] for v in normalize(controls,SUGGESTED).values()]
    require(totals==[45,55],"F4 arithmetic changed")
    load_check=stress(root,out/"load")
    require(load_check["completed"]==100 and load_check["accepted_slots"]==1200,"Replay jobs incomplete")
    return dict(tests=sum(line.endswith(" ... ok") or line=="ok" for line in tests.splitlines()),
                summary=[x for x in tests.splitlines() if x.startswith("Ran ")][-1],
                F4_test_only=totals,Q7=planted_claims(out/"q7"),I=injections(root,out/"injection"),
                L5=bad_inputs(root,out/"bad-inputs"),replay=load_check)


def sample_summary(folder,out):
    from operations import trace
    from .cards import export_cards
    started=perf_counter()
    trace(folder/"paired-review",out/"trace.json")
    elapsed=perf_counter()-started
    export_cards(folder/"paired-review",out/"cards")
    book=load(folder/"prepared/media.json")
    sources=load(folder/"prepared/similar-projects.json")["hits"]
    summary,lock,scores,_=_verify_source_run(folder/"paired-review")
    check_reader(lock)
    require(lock["input_sha256"]==file_hash(folder/"prepared/blind-bundle.json"),"Prepared input changed")
    hashes=load(folder/"prepared/input-digests.json")
    require(all(file_hash(folder/"input"/name)==value for name,value in hashes.items()),
            "Media or input metadata changed")
    require(all(r["eligible_score"] is None for r in scores.values()),"Unexpected synthetic eligibility")
    return dict(slide_lines=len(book["deck"]),segments=len(book["audio"]),duration=book["metadata"]["seconds"],
        reference_counts={k:sum(s["kind"]==k for s in sources) for k in ("public_repo","past_hackathon")},
        leading_match=sources[0]["title"],model_medians={k:v["centers"] for k,v in scores.items()},
        unlinked_spans=len(load(folder/"paired-review/coverage.json")["unlinked_spans"]),
        eligible=False,trace_seconds=round(elapsed,4),head=summary["head"])


def later(folder,out,tolerance):
    """L6, first 10 inputs from the same registered cohort. Never backdate runs."""
    from engine.aggregation import number
    require(number(tolerance,0,4),"Choose explicit tolerance")
    spec=load(folder/"cohort-spec.json")
    rows,summary,at=read_cohort(folder/"paired",spec)
    require(datetime.now(timezone.utc)-datetime.fromisoformat(at)>=timedelta(days=7),
            "The one-week interval has not elapsed")
    prior=load(folder/"paired/cohort.lock.json")
    spec["projects"]=spec["projects"][:10]
    require(len(spec["projects"])==10,"Missing ten-project sample")
    models=Path(os.environ["WS_MODELS"])
    backend=check_reader(prior)(provisioned(models))
    try:
        run_cohort(spec,backend,out)
    finally:
        backend.close()
    current=load(out/"cohort.lock.json")
    for key in ("engines","source","reader","templates","tools","settings","schema","prompts",
                "role_examples","role_task","policy","rubric","cohort_source"):
        require(prior[key]==current[key],"Rerun configuration changed: "+key)
    new,report,_=read_cohort(out,spec)
    originals={(r["team"],r["area"]):r["score"] for r in rows}
    diffs=[dict(team=r["team"],area=r["area"],delta=abs(r["score"]-originals[r["team"],r["area"]]))
           for r in new]
    require(len(diffs)==20,"Incomplete L6 comparison")
    save(out/"comparison.json",dict(differences=diffs,tolerance=tolerance,original=summary["head"],
            new=report["head"],within_tolerance=all(d["delta"]<=tolerance for d in diffs)))
