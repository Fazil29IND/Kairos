"""Synthetic messy-input stress harness verifying safe abstention/quarantine."""
from __future__ import annotations

from engine.evaluator import make_response, request


def run_stress_cases() -> dict[str, object]:
    cases: list[tuple[str, str, dict, list[dict], str]] = [
        (
            "empty_slide_text",
            "idea",
            {"P1": {"kind": "slide", "where": "s:1", "text": "   "}, "D1": {"kind": "demo", "where": "d:1", "text": "ok"}},
            [],
            "abstain_or_no_primary",
        ),
        (
            "placeholder_redacted",
            "idea",
            {"P1": {"kind": "slide", "where": "s:1", "text": "[REDACTED]"}, "D1": {"kind": "demo", "where": "d:1", "text": "ok"}},
            [],
            "abstain_or_no_primary",
        ),
        (
            "missing_independent_proof",
            "pitch",
            {"P1": {"kind": "slide", "where": "s:1", "text": "Real problem described."}},
            [],
            "abstain_or_no_proof",
        ),
        (
            "unicode_emoji_text",
            "idea",
            {
                "P1": {"kind": "slide", "where": "s:1", "text": "Café waste — réduit le gaspillage ♻️"},
                "D1": {"kind": "demo", "where": "d:1", "text": "Pilot recorded 2 runs."},
            },
            [{"source": "P1", "quote": "Café waste — réduit le gaspillage ♻️", "checks": {"D1": "supports"}, "status": "supported", "demo_support": True, "review": False, "locators": {"P1": "s:1", "D1": "d:1"}}],
            "handled_cleanly",
        ),
    ]
    results = []
    passed = 0
    for name, area, ev, claims, expect in cases:
        try:
            req = request(area, ev, claims)
            ok = (not req["primary"]) if expect == "abstain_or_no_primary" else (not req["independent"]) if expect == "abstain_or_no_proof" else bool(req["primary"])
            if ok and expect == "handled_cleanly":
                out = make_response(req, {"P1": {"problem": 0.9, "action": 0.1, "outcome": 0.0, "slogan": 0.0}})
                ok = out.get("score") in (1, 2, 3, 4, 5)
        except ValueError:
            ok = expect in {"abstain_or_no_primary", "abstain_or_no_proof"}
        passed += int(ok)
        results.append({"case": name, "passed": ok})
    return {"passed": passed, "total": len(cases), "results": results}
