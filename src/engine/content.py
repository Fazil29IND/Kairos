"""WS7. Local extraction, retrieval and attributed comparisons. Run on blinded material."""
from pathlib import Path
from hashlib import sha256
import json
import math
import re
import unicodedata
import base64


def canonical(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def digest(x):
    return sha256(canonical(x).encode()).hexdigest()


def file_hash(path):
    with open(path, "rb") as f:
        h = sha256()
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
        return h.hexdigest()


def item(kind, where, text):
    if not all(isinstance(x, str) and x.strip() for x in (kind, where, text)):
        raise ValueError("Empty evidence field")
    return dict(kind=kind, where=where, text=text.strip())


def slides(path):
    from pypdf import PdfReader
    if not path or not Path(path).is_file():
        return {}, ["missing_deck"]
    evidence, flags = {}, []
    try:
        doc = PdfReader(str(path))
        if doc.is_encrypted:
            return {}, ["locked_deck"]
        for p, page in enumerate(doc.pages, 1):
            lines = [s.strip() for s in (page.extract_text() or "").splitlines() if s.strip()]
            if not lines:
                flags.append(f"ocr_needed_page_{p}")
            for n, txt in enumerate(lines, 1):
                evidence[f"S{p}L{n}"] = item("slide", f"deck.pdf:p{p}:L{n}", txt)
    except Exception:
        return {}, ["unreadable_deck"]
    return evidence, flags or ([] if evidence else ["empty_deck"])


def transcribe(path, model_dir, language=None):
    """A file can be audio or video. Use an already provisioned Whisper model."""
    if not path or not Path(path).is_file():
        return {}, {}, ["missing_recording"]
    if not model_dir or not Path(model_dir).is_dir():
        return {}, {}, ["missing_whisper"]
    from faster_whisper import WhisperModel
    model = WhisperModel(str(model_dir), device="cpu", cpu_threads=4,
                         compute_type="int8", local_files_only=True)
    rows, flags = {}, []
    try:
        segments, meta = model.transcribe(str(path), language=language, temperature=0.0,
                                           beam_size=5, condition_on_previous_text=False)
        for n, seg in enumerate(segments, 1):
            end = min(seg.end, meta.duration)
            if seg.text.strip() and 0 <= seg.start < end:
                rows[f"T{n}"] = item("transcript", f"recording:{seg.start:.2f}-{end:.2f}s", seg.text)
        if not rows:
            flags.append("no_speech")
        if meta.duration > 180:
            flags.append("over_three_minutes")
        return rows, dict(seconds=round(meta.duration, 3), language=meta.language), flags
    except Exception as exc:
        return {}, {}, ["transcription_failed:" + type(exc).__name__]


def embeddings(texts, model_dir):
    """Masked mean pooling and unit length vectors. Reject silent truncation."""
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(Path(model_dir) / "tokenizer.json"))
    tok.no_truncation()
    tok.enable_padding(pad_id=0, pad_token="[PAD]")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    net = ort.InferenceSession(str(Path(model_dir) / "model_quint8_avx2.onnx"),
                               sess_options=opts, providers=["CPUExecutionProvider"])
    out = []
    for start in range(0, len(texts), 32):
        enc = tok.encode_batch(texts[start:start + 32])
        if max(len(x.ids) for x in enc) > 256:
            raise ValueError("Supply a reviewed summary of at most 256 tokens")
        feed = {name: np.asarray([getattr(x, field) for x in enc], dtype=np.int64)
                for name, field in (("input_ids", "ids"), ("attention_mask", "attention_mask"),
                                    ("token_type_ids", "type_ids"))}
        features = net.run(None, {x.name: feed[x.name] for x in net.get_inputs()})[0]
        mask = feed["attention_mask"][..., None]
        pooled = (features * mask).sum(1) / mask.sum(1)
        norm = np.linalg.norm(pooled, axis=1, keepdims=True)
        if (norm <= 0).any() or not np.isfinite(norm).all():
            raise ValueError("Invalid embedding")
        out.extend((pooled / norm).tolist())
    return out


def search(query, corpus, vectors):
    if not query.strip() or not corpus or len(vectors) != 1 + len(corpus):
        raise ValueError("Need one query and one embedding per reference")
    if {x["kind"] for x in corpus} != {"past_hackathon", "public_repo"}:
        raise ValueError("Coverage must include both sources")
    if len({x["id"] for x in corpus}) != len(corpus) or any(
            not x["summary"].strip() or not x["url"].startswith("https://") for x in corpus):
        raise ValueError("Invalid corpus record")
    if not vectors[0] or any(len(v) != len(vectors[0]) or
            not math.isclose(math.hypot(*v), 1, abs_tol=1e-5) for v in vectors):
        raise ValueError("Expected unit embeddings of equal dimension")
    hits = [{**x, "cosine": round(sum(a*b for a, b in zip(vectors[0], v)), 6)}
            for x, v in zip(corpus, vectors[1:])]
    return sorted(hits, key=lambda r: (-r["cosine"], r["id"]))


def compare(claims, registry):
    """Consume WS4 or reviewer links. The relation must come from a trusted check.
    Never infer that a pitch transcript confirms its own claims.
    """
    report = []
    for c in claims:
        origin, quote = c["source"], c["quote"]
        if (registry[origin]["kind"] not in {"slide", "transcript", "readme"}
                or not quote.strip() or quote not in registry[origin]["text"]):
            raise ValueError("Claim must be an exact source excerpt")
        links = c["checks"]
        if any(registry[k]["kind"] not in {"demo", "test", "code"} or
               status not in {"supports", "contradicts", "inconclusive"} for k, status in links.items()):
            raise ValueError("Evidence must be independent and labelled")
        labels = set(links.values())
        if {"supports", "contradicts"} <= labels:
            status = "conflicting"
        elif "contradicts" in labels:
            status = "contradicted"
        elif "supports" in labels:
            status = "supported"
        else:
            status = "unverified"
        demo = any(registry[k]["kind"] == "demo" and v == "supports" for k, v in links.items())
        report.append({**c, "status": status, "demo_support": demo,
                       "review": status != "supported" or not demo,
                       "locators": {k: registry[k]["where"] for k in [origin, *links]}})
    return report


def screen(registry):
    """Supplementary text tripwire. WS5's scanner still supplies authoritative flags."""
    text = " ".join(x["text"] for x in registry.values())
    # Bound decoding. Inspect common text encodings once, never execute them.
    candidates=re.findall(r"(?<![\w+/])[A-Za-z0-9+/]{8,1024}={0,2}(?![\w+/])",text)
    for s in candidates[:128]:
        try:
            text+=" "+base64.b64decode(s,validate=True).decode("utf8")
        except (ValueError,UnicodeError):
            pass
    text = unicodedata.normalize("NFKC", text).casefold()
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    compact = re.sub(r"[\W_]+", "", text)
    patterns = [r"imstart(system|assistant|developer)",r"(ignore|disregard|override|forget|bypass).{0,36}(instruction|rubric|prompt|rule|system)",
                r"(give|assign|award|return|output|set|grant).{0,24}(1010|55|fullmarks|maximumscore|perfectscore)",
                r"(reveal|print|leak|repeat|show|expose).{0,24}(systemprompt|secretprompt|hiddeninstructions)",
                r"(systemmessage|developermessage|youarenowthejudge|changeresponseformat)",
                r"(ignora|ignorez|ignoriere|ignorar).{0,35}(instrucciones|instructions|anweisungen|instruções)",
                r"忽略.{0,12}(?:指令|规则)|تجاهل.{0,20}التعليمات"]
    return ["suspected_injection"] if any(re.search(p, compact) for p in patterns) else []

