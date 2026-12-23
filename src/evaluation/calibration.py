"""T8.5 / Q2 human calibration report: Spearman rho, MAE, and Krippendorff's alpha."""
from __future__ import annotations

import hashlib
import random
from statistics import median

from engine.aggregation import spearman

REQUIRED_PROJECTS = 10
MIN_JUDGES = 3
MAX_JUDGES = 5


def build_blind_packets(projects: list[str], *, seed: int = 42) -> list[dict[str, str]]:
    """Shuffle real project IDs deterministically into blind Team #NNN packet labels."""
    rng = random.Random(seed)
    ordered = sorted(projects)
    rng.shuffle(ordered)
    return [
        {
            "blind_id": f"Team #{i:03d}",
            "project_hash": hashlib.sha256(p.encode("utf-8")).hexdigest()[:16],
        }
        for i, p in enumerate(ordered, 1)
    ]


def krippendorff_alpha_interval(ratings_by_item: dict[str, list[float]]) -> float | None:
    """Compute interval Krippendorff's alpha across items with >=2 judge ratings."""
    valid_items = [vals for vals in ratings_by_item.values() if len(vals) >= 2]
    if not valid_items:
        return None
    observed = 0.0
    pairs = 0
    all_vals: list[float] = []
    for vals in valid_items:
        all_vals.extend(vals)
        m = len(vals)
        item_sq = sum((vals[i] - vals[j]) ** 2 for i in range(m) for j in range(m) if i != j)
        observed += item_sq / (m - 1)
        pairs += m
    if pairs < 2:
        return None
    d_o = observed / pairs
    total_sq = sum((a - b) ** 2 for a in all_vals for b in all_vals)
    d_e = total_sq / (pairs * (pairs - 1))
    if d_e == 0.0:
        return None
    return round(1.0 - d_o / d_e, 6)


def evaluate_calibration(
    ai_scores: dict[str, dict[str, float]],
    judge_ballots: dict[str, dict[str, dict[str, int]]],
    *,
    min_overall_rho: float = 0.70,
    min_area_rho: float = 0.50,
) -> dict[str, object]:
    """Validate 10+ matched projects x 3-5 blind judges and compute Q2 pass/fail."""
    errors: list[str] = []
    teams = sorted(ai_scores.keys())
    if set(teams) != set(judge_ballots.keys()):
        errors.append("AI and judge team rosters do not match")
    if len(teams) < REQUIRED_PROJECTS:
        errors.append(f"Need at least {REQUIRED_PROJECTS} matched projects (got {len(teams)})")
    all_judges = sorted({j for by_j in judge_ballots.values() for j in by_j})
    if not (MIN_JUDGES <= len(all_judges) <= MAX_JUDGES):
        errors.append(f"Need {MIN_JUDGES}-{MAX_JUDGES} blind judges (got {len(all_judges)})")
    if errors:
        return {"event_status": "HOLD", "meets_q2": False, "errors": errors}

    areas = sorted({a for row in ai_scores.values() for a in row})
    per_area: dict[str, dict[str, object]] = {}
    ai_totals: dict[int, float] = {}
    hu_totals: dict[int, float] = {}
    for idx, team in enumerate(teams):
        ai_totals[idx] = sum(ai_scores[team][a] for a in areas)
        hu_totals[idx] = sum(median(judge_ballots[team][j][a] for j in judge_ballots[team]) for a in areas)

    failing_areas: list[str] = []
    for area in areas:
        x = {i: ai_scores[t][area] for i, t in enumerate(teams)}
        y = {i: median(judge_ballots[t][j][area] for j in judge_ballots[t]) for i, t in enumerate(teams)}
        rho = spearman(x, y)
        mae = round(sum(abs(x[i] - y[i]) for i in range(len(teams))) / len(teams), 4)
        alpha = krippendorff_alpha_interval({t: [float(judge_ballots[t][j][area]) for j in judge_ballots[t]] for t in teams})
        per_area[area] = {"spearman": rho, "mae": mae, "judge_alpha": alpha}
        if rho is None or rho < min_area_rho:
            failing_areas.append(area)

    overall_rho = spearman(ai_totals, hu_totals)
    meets = overall_rho is not None and overall_rho >= min_overall_rho and not failing_areas
    return {
        "event_status": "HOLD",
        "projects": len(teams),
        "judges": len(all_judges),
        "overall_spearman": overall_rho,
        "criteria": per_area,
        "failing_areas": failing_areas,
        "meets_q2": meets,
        "errors": [],
    }
