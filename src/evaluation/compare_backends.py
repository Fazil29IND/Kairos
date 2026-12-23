"""Side-by-side backend comparison report (L1 GGUF vs L2 Ollama vs Cloud API)."""
from __future__ import annotations

from statistics import median

from engine.aggregation import spearman


def compare_backends(runs: dict[str, dict[str, float]], latencies_ms: dict[str, list[float]] | None = None) -> dict[str, object]:
    """Compare named backend score maps on the exact same project/area keys."""
    names = sorted(runs.keys())
    if len(names) < 2:
        raise ValueError("Provide at least two backends to compare")
    common = sorted(set.intersection(*(set(runs[n].keys()) for n in names)))
    if not common:
        raise ValueError("No overlapping scored items across backends")
    pairs: dict[str, dict[str, object]] = {}
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            x = {idx: runs[a][k] for idx, k in enumerate(common)}
            y = {idx: runs[b][k] for idx, k in enumerate(common)}
            flips = sum(1 for k in common if runs[a][k] != runs[b][k])
            mae = round(sum(abs(runs[a][k] - runs[b][k]) for k in common) / len(common), 4)
            pairs[f"{a}_vs_{b}"] = {
                "common_items": len(common),
                "spearman": spearman(x, y),
                "mae": mae,
                "flip_rate": round(flips / len(common), 4),
            }
    timing = {
        n: round(median(latencies_ms[n]), 1)
        for n in names
        if latencies_ms and latencies_ms.get(n)
    }
    return {"backends": names, "common_items": len(common), "pairs": pairs, "median_latency_ms": timing}
