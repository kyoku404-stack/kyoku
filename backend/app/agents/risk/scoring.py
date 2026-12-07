"""Transparent risk scoring and classification for Phase 4.16."""

from __future__ import annotations

from backend.app.agents.risk.contracts import RiskSeverity


def validate_likelihood_impact(likelihood: int, impact: int) -> None:
    """Validate that likelihood and impact are within 1..5."""
    if not (1 <= likelihood <= 5):
        raise ValueError(f"likelihood must be between 1 and 5 (got {likelihood})")
    if not (1 <= impact <= 5):
        raise ValueError(f"impact must be between 1 and 5 (got {impact})")


def compute_risk_score(likelihood: int, impact: int) -> int:
    """Compute Risk Score = Likelihood * Impact (1..25)."""
    validate_likelihood_impact(likelihood, impact)
    return likelihood * impact


def classify_risk_severity(score: int) -> RiskSeverity:
    """Map numeric risk score (1..25) to severity band."""
    if score <= 4:
        return "low"
    if score <= 9:
        return "moderate"
    if score <= 16:
        return "high"
    return "critical"
