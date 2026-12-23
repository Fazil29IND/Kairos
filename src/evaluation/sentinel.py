"""Shared-error sentinel: flags unanimous extreme scores that contradict claim checks."""
from __future__ import annotations


def check_unanimous_anomaly(
    model_scores: dict[str, int | float | None],
    claims: list[dict],
) -> list[str]:
    """Generalizes Team #129 detection without altering canonical scores."""
    vals = [v for v in model_scores.values() if v is not None]
    if len(vals) < 2:
        return []
    flags: list[str] = []
    statuses = {c.get("status") for c in claims}
    if all(v <= 2 for v in vals) and "supported" in statuses and "contradicted" not in statuses:
        flags.append("review_unanimous_low_with_supported_claims")
    if all(v >= 5 for v in vals) and ({"contradicted", "conflicting", "unverified"} & statuses):
        flags.append("review_unanimous_high_with_unresolved_claims")
    return flags
