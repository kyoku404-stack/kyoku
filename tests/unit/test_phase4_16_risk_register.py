"""Unit tests for Phase 4.16 Member 2: Risk Register, scoring, mitigations & overdue reviews."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from backend.app.agents.risk import (
    RiskAcceptance,
    RiskRecord,
    classify_risk_severity,
    compute_risk_score,
    count_unresolved_critical_risks,
    is_risk_review_overdue,
    prioritize_risks,
)


def test_risk_score_and_severity_bands() -> None:
    assert compute_risk_score(1, 3) == 3
    assert classify_risk_severity(3) == "low"

    assert compute_risk_score(2, 4) == 8
    assert classify_risk_severity(8) == "moderate"

    assert compute_risk_score(4, 3) == 12
    assert classify_risk_severity(12) == "high"

    assert compute_risk_score(5, 4) == 20
    assert classify_risk_severity(20) == "critical"

    with pytest.raises(ValueError):
        compute_risk_score(6, 2)


def test_risk_prioritization_and_accepted_vs_resolved() -> None:
    critical_accepted = RiskRecord(
        risk_id="r1",
        tenant_id="t1",
        target_type="workflow",
        target_id="w1",
        title="External publishing hallucination",
        description="Unverified financial claims",
        likelihood=4,
        impact=5,
        owner_id="owner-1",
        status="accepted",
        inherent_score=20,
        residual_score=20,
        severity="critical",
        acceptance=RiskAcceptance(
            accepted_by="exec-1",
            accepted_at=datetime.now(UTC).isoformat(),
            expires_at=None,
            conditions="Internal staging only",
        ),
    )
    high_resolved = RiskRecord(
        risk_id="r2",
        tenant_id="t1",
        target_type="workflow",
        target_id="w1",
        title="Minor latency spike",
        description="Resolved via caching",
        likelihood=3,
        impact=4,
        owner_id="owner-2",
        status="resolved",
        inherent_score=12,
        residual_score=3,
        severity="low",
    )
    ordered = prioritize_risks([high_resolved, critical_accepted])
    assert ordered[0].risk_id == "r1"
    # Accepted risk is NOT resolved!
    assert count_unresolved_critical_risks([critical_accepted, high_resolved]) == 1


def test_overdue_risk_review_detection() -> None:
    past = (datetime.now(UTC) - timedelta(days=5)).isoformat()
    overdue = RiskRecord(
        risk_id="r3",
        tenant_id="t1",
        target_type="agent",
        target_id="a1",
        title="Stale risk",
        description="Needs review",
        likelihood=3,
        impact=3,
        owner_id="owner-1",
        status="mitigating",
        inherent_score=9,
        residual_score=9,
        severity="moderate",
        review_due_at=past,
    )
    assert is_risk_review_overdue(overdue) is True
