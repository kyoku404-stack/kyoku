"""Risk prioritization and acceptance helpers."""

from __future__ import annotations

from collections.abc import Iterable

from backend.app.agents.risk.contracts import RiskRecord


def prioritize_risks(risks: Iterable[RiskRecord]) -> list[RiskRecord]:
    """Sort risks descending by residual_score, then inherent_score."""
    return sorted(
        risks,
        key=lambda r: (r.residual_score or r.inherent_score, r.inherent_score),
        reverse=True,
    )


def count_unresolved_critical_risks(risks: Iterable[RiskRecord]) -> int:
    """Count critical risks that have not been resolved (accepted != resolved)."""
    return sum(
        1
        for risk in risks
        if risk.severity == "critical" and risk.status != "resolved"
    )
