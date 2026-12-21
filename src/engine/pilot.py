"""Reproducible pilot. No event data or judge labels are generated."""
import os
import json
import sqlite3
import tempfile
from pathlib import Path
from .content import item, file_hash, digest
from .scorer import Local, verify

MODEL_SHA = {
    "qwen3": "33bcc57074ec7b6eada5a90651ee546ec0c2b271002c22baf9f1b2dd1e8f75cb",
    "smollm2": "2fa3f013dcdd7b99f9b237717fa0b12d75bbb89984cc1274be1471a465bac9c2",
    "whisper/model.bin": "dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1",
    "whisper/config.json": "a73a28cdfe1c43ccc7202fa333d1f89c202477271407ae9a7f19afa52039cac8",
    "whisper/tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
    "whisper/vocabulary.txt": "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
    "encoder/tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "encoder/model_quint8_avx2.onnx": "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21"
}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def save(path, obj):
    Path(path).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf8")


def provisioned(root):
    paths = {"qwen3":Path(os.environ.get("WS_QWEN",root/"Qwen3-0.6B-Q4_0.gguf")),
             "smollm2":root/"smol"/"SmolLM2-360M-Instruct-Q4_K_M.gguf"}
    for key,h in MODEL_SHA.items():
        if file_hash(paths.get(key,root/key)) != h:
            raise ValueError("Model file mismatch: "+key)
    return paths


def booking_demo():
    """Run a tiny test-only workflow. This proves only the observed two attempts."""
    conn=sqlite3.connect(":memory:")
    try:
        conn.execute("create table pickup (job integer primary key, driver integer)")
        result=[]
        for n in (1,2):
            count=conn.execute("insert or ignore into pickup values(7,?)",(n,)).rowcount
            result.append(f"driver {n} "+("reserved" if count else "rejected"))
        total=conn.execute("select count(*) from pickup").fetchone()[0]
        if total!=1 or result!=["driver 1 reserved","driver 2 rejected"]:
            raise RuntimeError("Fixture failed")
        return item("demo","demo.log:L1","Job 7, two sequential attempts: "+", ".join(result)+".")
    finally:
        conn.close()


class Replay:
    """Use only exact request matches from an integrity-checked pilot log."""
    def __init__(self,folder):
        lock=load(folder/"pilot.lock.json")
        summary=load(folder/"summary.json")
        if digest(lock)!=summary["freeze"]:
            raise ValueError("Freeze mismatch")
        self.rows=verify(folder/"audit.jsonl",digest(lock),summary["head"])
        self.models={k:lock["engines"][k] for k in ("qwen3","smollm2")}
        self.records={(r["request_hash"],r["model"],r["run"]):r for r in self.rows
                      if r["event"] in {"accepted","abstained"}}

    def __call__(self, model, run, req):
        row=self.records[(digest(req),model,run)]
        return row["raw"],row["usage"]

