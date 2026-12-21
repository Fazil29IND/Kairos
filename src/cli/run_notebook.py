"""Run the main notebook in a fresh Jupyter kernel. Keep archived outputs intact."""
from pathlib import Path
import asyncio
import os
import sys
import nbformat
from nbclient import NotebookClient

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    root = Path(__file__).resolve().parents[2]
    mode = "live" if os.getenv("WS_MODELS") else "replay"
    book = nbformat.read(root / "notebooks/WS7_WS8.ipynb", as_version=4)
    book.cells.append(nbformat.v4.new_code_cell("print(dest.resolve())"))
    NotebookClient(
        book,
        timeout=600,
        kernel_name="python3",
        resources={"metadata": {"path": str(root)}},
    ).execute()
    folder = Path(book.cells.pop().outputs[0].text.strip())
    nbformat.validate(book)
    fn = folder / ("WS7_WS8-" + mode + ".ipynb")
    nbformat.write(book, fn)
    print("New notebook and outputs:", fn)
