"""Package the offline Windows localhost rehearsal build."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ["mark.svg", "demo/pitch.wav", "demo/deck.pdf", "demo/Kairos_Scoring_Review.pdf"]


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
    (ROOT / "rehearsal").mkdir(exist_ok=True)
    output = offline_bundle()
    print(output.relative_to(ROOT), output.stat().st_size)


if __name__ == "__main__":
    main()
