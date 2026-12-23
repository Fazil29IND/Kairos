"""Package the Windows rehearsal build or the minimal Vercel source tree."""
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ["mark.svg", "demo/pitch.wav", "demo/deck.pdf", "demo/Kairos_Scoring_Review.pdf"]


def source_bundle():
    output = ROOT / "rehearsal/Kairos-vercel-source.zip"
    required = [
        ".vercelignore", "Cargo.lock", "Cargo.toml", "api/axum.rs", "vercel.json",
        "crates/kairos-core/Cargo.toml", "src/bin/server.rs",
        "archive/reports/pilot.lock.json", "archive/reports/summary.json", "archive/reports/audit.jsonl",
        "web/package.json", "web/package-lock.json", "web/index.html", "web/tsconfig.json",
        "web/vite.config.ts", "web-data/pilot.json", "web-data/rubric.json",
        "web-data/benchmarks.json", "web-data/cohort_comparison.json", "web-data/v1_probe.json",
    ]
    files = [ROOT / name for name in required] + [ROOT / "web/public" / name for name in PUBLIC]
    files.extend((ROOT / "crates/kairos-core/src").glob("*.rs"))
    files.extend(p for p in (ROOT / "web/src").rglob("*") if p.suffix in {".css", ".ts", ".tsx"})
    if any(not p.is_file() or p.resolve() != p or ".local." in p.name for p in files):
        raise SystemExit("Unexpected or missing build input. Review the source list.")
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for path in sorted(files):
            archive.write(path, path.relative_to(ROOT).as_posix())
    return output


def offline_bundle():
    dist = ROOT / "web/dist"
    output = ROOT / "rehearsal/Kairos-offline.zip"
    server = ROOT / "target/release/server.exe"
    assets = sorted(p for p in (dist / "assets").glob("*") if p.suffix in {".woff2", ".css", ".js"})
    files = [dist / name for name in ["index.html", *PUBLIC]] + assets
    if not server.is_file() or not assets or not all(p.is_file() for p in files):
        raise SystemExit("Build the Windows release server and web/dist before packaging.")
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.write(server, "server.exe")
        archive.write(ROOT / "docs/Presentation.md", "Presentation.md")
        for path in files:
            archive.write(path, "web/dist/" + path.relative_to(dist).as_posix())
        archive.writestr("START.txt", "Kairos – HOLD. Controlled demonstrations only.\r\n"
                         "Extract all files and run server.exe. Keep its window open.\r\n"
                         "Open http://127.0.0.1:3001/ in a browser.\r\n"
                         "Select Present. Use left/right for chapters and N for notes.\r\n"
                         "Press Ctrl+C in the server window to stop.\r\n")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", action="store_true", help="Package only the Vercel build inputs")
    (ROOT / "rehearsal").mkdir(exist_ok=True)
    output = source_bundle() if parser.parse_args().source else offline_bundle()
    print(output.relative_to(ROOT), output.stat().st_size)


if __name__ == "__main__":
    main()
