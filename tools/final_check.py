"""Read-only review of the complete local Kairos installation. Never executes submissions.

Requires local-only assets excluded from Git (runtime/, models/, runs/, files.sha256,
runs/final-check/inventory.json) plus PyMuPDF, Node.js, and Windows PowerShell.
On a clean GitHub clone, run ``python -B tools/check_repo.py`` instead.
"""
from __future__ import annotations
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit
from hashlib import sha256
from importlib import metadata, util
from datetime import datetime, timezone
import base64, csv, io, json, os, re, subprocess, sys, wave, zipfile

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path[:0] = [str(ROOT / d) for d in ("runtime", "src", "src/cli")]
from engine.content import digest
from engine.scorer import verify
from engine.pilot import provisioned
from ws78.cohort import check_cohort_outputs

FINAL = Path("runs/final-verification")
SNAPSHOT = Path("runs/diagnosis/before")
INVENTORY = Path("runs/final-check/inventory.json")
counts = Counter()
errors = []
entries = {}
optional = []
folders = []
empty = []
versions = {}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def strict(pairs):
    obj = dict(pairs)
    need(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def invalid(value):
    raise ValueError(f"invalid JSON number {value}")


def decode(data):
    return json.loads(data, object_pairs_hook=strict, parse_constant=invalid)


def load(path):
    return decode(Path(path).read_text(encoding="utf-8-sig"))


def check_file_hash(p, expected):
    path = Path(p).resolve().relative_to(ROOT).as_posix()
    need(path in entries and entries[path]["sha256"] == expected, f"missing or different digest for {path}")


def protect(label, func, *args):
    try:
        func(*args)
    except Exception as exc:
        errors.append(f"{label} | {type(exc).__name__} | {exc}")


def inventory():
    def on_error(e):
        raise e
    for base, dirs, names in os.walk(".", onerror=on_error):
        if Path(base) == Path(".") and ".git" in dirs:
            dirs.remove(".git")
        d = Path(base)
        folders.append(d.as_posix())
        if not dirs and not names:
            empty.append(d.as_posix())
        for child in dirs + names:
            p = d / child
            need(not (p.is_symlink() or p.is_junction()), f"linked path {p}")
            need(p.resolve().is_relative_to(ROOT), f"outside installation {p}")
        for name in names:
            path = d / name
            if path == INVENTORY:
                continue
            h = sha256()
            with path.open("rb") as fh:
                for chunk in iter(lambda: fh.read(2**20), b""):
                    h.update(chunk)
            entries[path.as_posix()] = {"bytes": path.stat().st_size, "sha256": h.hexdigest()}


def links(text, base=None, names=None):
    for link in re.findall(r'\]\(([^)]+)\)', text):
        url = urlsplit(link)
        if url.scheme in ("https", "http", "mailto") or not url.path:
            continue
        path = unquote(url.path)
        if names is not None:
            need(path in names, f"broken ZIP link {path}")
        else:
            target = (base / path).resolve()
            recording_self = "--record" in sys.argv and target == INVENTORY.resolve()
            need(target.is_relative_to(ROOT) and (target.exists() or recording_self), f"broken link {path}")
        counts["local_links"] += 1


def audit_log(path):
    d = path.parent
    if path.name == "observations.jsonl":
        rows = [decode(line) for line in path.read_text(encoding="utf8").splitlines()]
        need(rows and all({"operation", "input", "expected", "observed"} <= r.keys() for r in rows),
             "invalid Q7 observation")
        counts["observations"] += len(rows)
        return
    locks = list(d.glob("*.lock.json"))
    need(len(locks) == 1, "expected one accompanying lock")
    mark = digest(load(locks[0]))
    if path.stem.isdigit():
        report = load(d / "result.json")
        heads = [r["head"] for r in report["records"] if r["team"] == "Team #" + path.stem]
        need(len(heads) == 1, "missing or duplicate recorded head")
        head = heads[0]
    else:
        summary = {"audit": "summary", "quality": "quality", "original-audit": "original-summary",
                   "injection": "injection-report", "cohort": "cohort"}[path.stem]
        report = load(d / (summary + ".json"))
        need(report["freeze"] == mark, "lock no longer matches report")
        head = report["head"]
    rows = verify(path, mark, head)
    if path.stem == "cohort":
        check_cohort_outputs(d)
    if path.stem == "quality":
        need(digest(report["metrics"]) == rows[-1]["metrics"], "quality report changed")
    if path.stem == "injection":
        core = {k: v for k, v in report.items() if k != "head"}
        need(digest(core) == rows[-1]["summary_sha256"], "injection report changed")
    if path.stem in ("audit", "original-audit"):
        out = Path("runs/diagnosis/original-exports") if path.stem == "original-audit" else d
        for key, h in rows[-1].get("outputs", {}).items():
            check_file_hash(out / key, h)
            counts["verified_exports"] += 1
    counts["audit_chains"] += 1
    counts["audit_records"] += len(rows)


def inspect_file(path):
    ext = path.suffix.lower()
    if entries[path.as_posix()]["bytes"] == 0:
        need(path.parts[0] == "runtime" and path.name in ("REQUESTED", "__init__.py", "py.typed", "__init__.pxd"),
             "unexpected empty file")
        counts["empty_package_markers"] += 1
    if ext == ".py":
        compile(path.read_bytes(), str(path), "exec")
        counts["python"] += 1
    elif ext == ".pyc":
        with path.open("rb") as f:
            need(f.read(4) == util.MAGIC_NUMBER, "Python bytecode version")
        counts["bytecode_headers"] += 1
    elif ext in (".dll", ".pyd", ".exe"):
        with path.open("rb") as f:
            need(f.read(2) == b"MZ", "binary signature")
        counts["pe_headers"] += 1
    elif ext == ".json":
        load(path)
        counts["json"] += 1
    elif ext == ".jsonl":
        audit_log(path)
    elif ext == ".md":
        links(path.read_text(encoding="utf-8-sig"), path.parent)
        counts["markdown"] += 1
    elif ext == ".ipynb":
        import nbformat
        book = nbformat.read(path, as_version=4)
        nbformat.validate(book)
        for c in book.cells:
            if c.cell_type == "code":
                compile(c.source, str(path), "exec")
                need(not any(o.output_type == "error" for o in c.outputs), "saved notebook error")
                if path.parent.name != "notebooks":
                    need(c.execution_count is not None, "unexecuted result cell")
        counts["notebooks"] += 1
    elif ext == ".html":
        text = path.read_text(encoding="utf-8-sig")
        need("<html" in text.lower() and "</html>" in text.lower(), "incomplete HTML")
        for code in re.findall(r"<script\b[^>]*>(.*?)</script>", text, re.I | re.S):
            proc = subprocess.run(["node", "--check", "-"], input=code, capture_output=True, encoding="utf8")
            need(proc.returncode == 0, proc.stderr[:200])
            counts["js_syntax"] += 1
        counts["html"] += 1
    elif ext == ".ps1":
        command = ("$issues=$null; $tokens=$null; "
                   "$null=[System.Management.Automation.Language.Parser]::ParseFile("
                   "$env:KAIROS_CHECK_FILE,[ref]$tokens,[ref]$issues); "
                   "if($issues.Count){ $issues; exit 1 }")
        proc = subprocess.run(["powershell.exe", "-NonInteractive", "-NoProfile", "-Command", command],
                              env=dict(os.environ, KAIROS_CHECK_FILE=str(path.resolve())), capture_output=True)
        need(proc.returncode == 0, str(proc.stdout[:300]))
        counts["powershell"] += 1
    elif ext in (".pdf", ".png"):
        import pymupdf
        with pymupdf.open(path) as doc:
            need(doc.page_count > 0 and not doc.needs_pass, "unreadable document")
            for page in doc:
                img = page.get_pixmap(matrix=pymupdf.Matrix(0.35, 0.35))
                need(img.width > 0 and img.height > 0, "failed rendering")
                if ext == ".pdf":
                    need(page.get_text().strip(), "blank PDF page")
                    counts["pdf_pages"] += 1
            counts[ext[1:]] += 1
    elif ext == ".wav":
        with wave.open(str(path), "rb") as wav:
            n = wav.getnframes()
            need(n > 0 and len(wav.readframes(n)) == n * wav.getnchannels() * wav.getsampwidth(), "short WAV")
        counts["wav"] += 1
    elif ext == ".mp4":
        need(path.name == "corrupted.mp4" and path.parent.name in ("bad-inputs", "inputs")
             and path.read_bytes() == b"synthetic non-video contents"
             and load(path.parent / "media-test.json")["corrupt_video_handled"] is True,
             "unrecognized or untested corrupt sample")
        counts["intentional_bad_media"] += 1
    elif ext == ".log" and path.name == "tests.log":
        need(path.read_text(encoding="utf8").strip().endswith("\nOK"), "failed test log")
        counts["test_logs"] += 1
    elif ext == ".zip":
        check_zip(path)

def check_zip(path):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        need(len(names) == len(z.namelist()) == 4 and names == {"Kairos_Scoring_Review.pdf",
             "Comparisons.csv", "Findings.md", "Case_Evidence.json"}, "unexpected package entries")
        need(z.testzip() is None, "ZIP checksum failure")
        need(z.read("Kairos_Scoring_Review.pdf") == Path("docs/Kairos_Scoring_Review.pdf").read_bytes(),
             "brief in package differs from local version")
        note = z.read("Findings.md").decode("utf-8-sig")
        links(note, names=names)
        need("C:\\" not in note and "../" not in note, "machine-specific link in package")
        for run in ("cohort", "paired"):
            metrics = load(FINAL / "inputs" / run / "cohort.json")
            need(f'{metrics["elapsed_seconds"]:.2f} seconds' in note
                 and f'{metrics["prompt_tokens"]:,}' in note, "outdated timings or prompt counts")
        need(z.read("Case_Evidence.json") == (FINAL / "case-evidence.json").read_bytes(), "case evidence differs")
        rows = list(csv.reader(io.StringIO(z.read("Comparisons.csv").decode("utf-8-sig"))))
        data = load(FINAL / "all-comparisons.json")
        need(len(rows) == len(data) + 1 == 61 and len(rows[0]) == 9, "wrong CSV dimensions")
        for line, item in zip(rows[1:], data, strict=True):
            a, b = item["original"], item["current"]
            expected = [item["team"], item["area"], a["qwen3"], a["smollm2"], item["before_gap"],
                        b["qwen3"], b["smollm2"], item["after_gap"], "Synthetic example only"]
            need(line == list(map(str, expected)), "CSV differs from notebook")
            counts["csv_matches"] += 1
        import pymupdf
        with pymupdf.open(stream=z.read("Kairos_Scoring_Review.pdf"), filetype="pdf") as brief:
            report = load(FINAL / "report.json")
            tests = report["checks"]["tests"]
            need(len(brief) == 1 and f"All {tests} tests passed" in " ".join(brief[0].get_text().split())
                 and f"{tests} automated tests passed" in note, "test count out of date")
        counts["zip_entries"] += len(names)


def check_vendor():
    installed = set()
    for record in Path("runtime").glob("*.dist-info/RECORD"):
        with record.open(encoding="utf8", newline="") as fp:
            for name, h, n in csv.reader(fp):
                ref = Path(name)
                if name.startswith("../../bin/") and ref.suffix == ".exe":
                    optional.append(name)
                    continue
                p = record.parent.parent / name
                need(p.resolve().is_relative_to((ROOT / "runtime").resolve()), f"outside package {name}")
                if not p.is_file() and record.parent.name.startswith("llama_cpp_python-") and ref.parts[0] in (
                        "bin", "include", "lib"):
                    optional.append(name)
                    continue
                item = entries[p.as_posix()]
                installed.add(p.as_posix())
                if h:
                    kind, encoded = h.split("=", 1)
                    actual = base64.urlsafe_b64encode(bytes.fromhex(item["sha256"])).decode().rstrip("=")
                    need(kind == "sha256" and actual == encoded and int(n) == item["bytes"],
                         f"package digest mismatch {p}")
                    counts["vendor_digests"] += 1
        counts["package_records"] += 1
    need(installed == {n for n in entries if n.startswith("runtime/")}, "unlisted runtime files")
    counts["runtime_files"] = len(installed)
    pins = {"llama-cpp-python": "0.3.18"}
    for path in ("requirements.txt", "requirements-live.txt"):
        pins.update(re.findall(r"(?m)^([\w-]+)==(\S+)", Path(path).read_text(encoding="utf-8-sig")))
    for name, version in pins.items():
        versions[name] = metadata.version(name)
        need(versions[name] == version, f"version mismatch {name}")
    provisioned(ROOT / "models")
    counts["model_assets"] = sum(n.startswith("models/") for n in entries)


def check_manifest(root):
    found = set()
    for line in (root / "files.sha256").read_text(encoding="utf8").splitlines():
        if not line:
            continue
        h, n = line.split("  ", 1)
        need(n not in found, "duplicate hash path")
        check_file_hash(root / n, h)
        found.add(n)
    need(found, "empty manifest")
    counts["workspace_entries" if root == Path(".") else "snapshot_entries"] = len(found)


def check_bundle(target, inputs, code):
    manifest = load(target / "checksums.json")
    for group, base in (("inputs", inputs), ("artifacts", target), ("implementation", code)):
        need(manifest[group], f"missing {group}")
        for n, h in manifest[group].items():
            check_file_hash(base / n, h)
            counts["run_fingerprints"] += 1
    counts["verification_manifests"] += 1


def check_sample():
    forms = load("runs/final-check/form-tests.json")["checks"]
    need(len(forms) == 2 and {f["form"] for f in forms} == {"Judge_Form.html", "Calibration_Form.html"},
         "missing form checks")
    for form in forms:
        check_file_hash(Path("forms") / form["form"], form["sha256"])
        need(form["result"].endswith("passed."), "form check failed")
    counts["form_receipts"] = len(forms)
    commands = load("runs/final-check/command-tests.json")["results"]
    need(len(commands) == 10 and set(commands.values()) == {"Passed"}, "CLI check failed")
    counts["command_receipts"] = len(commands)
    area_scores = load("runs/final-check/single/scores.json")
    need(area_scores == load("runs/final-live/scores.json") == load("runs/evidence-review/paired-review/scores.json"),
         "single-project output changed")
    for file in Path("runs/evidence-review/prepared").iterdir():
        need(file.read_bytes() == (Path("runs/final-prepared") / file.name).read_bytes(),
             f"sample preparation differs {file.name}")
    decisions = load("runs/final-check/cohort/cohort.json")["metrics"]["decisions"]
    need(len(decisions) == 2 and {r["area"] for r in decisions} == set(area_scores), "missing batch result")
    for row in decisions:
        item = area_scores[row["area"]]
        need(all(item.get(k) == v for k, v in row.items()), f"batch differs {row['area']}")
    test = load("runs/final-check/injection/injection-report.json")["details"][0]
    need(test["flagged"] and test["score_after"] is None and test["status_after"] == "review"
         and not test["leaked"], "injection not quarantined")
    need(load("runs/final-check/injection/injection.lock.json")["reader"]["name"] == "evidence-roles-v3",
         "incorrect live reader")
    counts["compared_sample_areas"] = len(decisions)


def check_final():
    report = load(FINAL / "report.json")
    original = load("runs/review-verified/all-comparisons.json")
    data = load(FINAL / "all-comparisons.json")
    need(data == original and len(data) == 60, "fresh comparisons differ from the documented results")
    need(len({(r["team"], r["area"]) for r in data}) == 60 and len({r["team"] for r in data}) == 30,
         "incomplete comparison set")
    need(sum(bool(r["before_gap"]) for r in data) == 7 and all(
        not r["after_gap"] and r["eligible_score"] is None for r in data), "review result changed")
    need(report["event_ranking"] is None and not report["official_calibration_run"]
         and report["event_status"] == "HOLD", "unexpected event decision")
    need(report["cohort"]["accepted"] == 360 and report["cohort"]["stable_triples"] == 120,
         "run count or repeatability changed")
    tests = (FINAL / "tests.log").read_text(encoding="utf8")
    need(f'Ran {report["checks"]["tests"]} tests' in tests, "test log differs from report")
    counts["fresh_comparisons"] = len(data)


def check_history():
    old = Path("runs/acceptance/previous-files.sha256").read_text(encoding="utf8").splitlines()
    prior = {name: h for h, name in (line.split("  ", 1) for line in old if line)}
    need(len(prior) == len(old) == 80, "incomplete historical manifest")
    changed = [n for n, h in prior.items() if entries[(SNAPSHOT / n).as_posix()]["sha256"] != h]
    need(len(changed) == 14, "historical version comparison changed")
    counts["pre_snapshot_version_differences"] = len(changed)
    counts["pre_snapshot_entries"] = len(prior)


def main():
    inventory()
    for path in sorted(entries):
        protect(path, inspect_file, Path(path))
    for root in (Path("."), SNAPSHOT):
        protect(root / "files.sha256", check_manifest, root)
    for base in (Path("."), SNAPSHOT):
        protect(base / "runs/verified", check_bundle, base / "runs/verified",
                base / "runs/acceptance", SNAPSHOT)
    protect("review-verified", check_bundle, Path("runs/review-verified"), Path("runs/evidence-review"),
            Path("runs/diagnosis/review-code"))
    protect("runtime", check_vendor)
    protect("sample", check_sample)
    protect("historical manifest", check_history)
    protect("final checksums", check_bundle, FINAL, FINAL / "inputs", Path("."))
    protect("fresh measurements", check_final)
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), excluded_self=INVENTORY.as_posix(),
                  files_scanned=len(entries), folders_including_root=len(folders),
                  bytes_scanned=sum(item["bytes"] for item in entries.values()),
                  checks=dict(counts), package_versions=versions, optional_wheel_entries=sorted(optional),
                  empty_folders=sorted(empty), errors=errors)
    if INVENTORY.is_file():
        previous = load(INVENTORY)
        need(previous["files_scanned"] == len(previous["files"]) and previous["errors"] == [],
             "invalid delivery inventory")
        for folder in sorted(set(previous["folders"]) - set(folders)):
            errors.append(f"Missing delivery folder | {folder}")
        for key, values in previous["files"].items():
            if entries.get(key) != values:
                errors.append(f"Missing or changed since delivery | {key}")
        result["additional_files"] = len(set(entries) - set(previous["files"]))
    elif "--record" in sys.argv and not errors:
        with INVENTORY.open("x", encoding="utf8") as out:
            json.dump(dict(result, folders=sorted(folders), files=entries), out, indent=2, sort_keys=True)
            out.write("\n")
        need(load(INVENTORY)["files"] == entries, "inventory readback mismatch")
    elif "--record" not in sys.argv:
        errors.append("Missing delivery inventory")
    print(json.dumps({k:v for k,v in result.items() if k != "optional_wheel_entries"},
                     indent=2, ensure_ascii=False))
    print("Optional wheel entries outside the deployed runtime:", len(optional))
    if errors:
        raise SystemExit(1)
    print("Local checks passed. Event ranking remains on hold.")


if __name__ == "__main__":
    main()
