"""Unit tests for Phase 4.16 Member 1: Governance policies, applicability & decision engine."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from backend.app.agents.errors import GovernanceDecisionBlockedError
from backend.app.agents.governance import (
    GovernanceAssessment,
    GovernanceDecision,
    GovernanceDecisionEngine,
    GovernancePolicyRegistry,
    GovernanceRequirement,
    GovernanceReview,
    GovernanceTarget,
    calculate_applicable_requirements,
    is_review_overdue,
)


def test_policy_registry_versioning_preserves_history() -> None:
    registry = GovernancePolicyRegistry()
    v1 = registry.get_latest("GOV-REQ-002")
    assert v1 is not None
    assert v1.version == 1

    bumped = registry.register_or_bump(
        GovernanceRequirement(
            requirement_id="GOV-REQ-002",
            title="Updated Evaluation Baseline",
            description="Requires adversarial safety suite.",
            category="evaluation",
            severity="critical",
            applicable_to=("agent", "workflow"),
            required_evidence_types=("evaluation",),
            version=1,
            enabled=True,
        )
    )
    assert bumped.version == 2
    assert registry.get_version("GOV-REQ-002", 1) == v1
    assert registry.get_latest("GOV-REQ-002") == bumped


def test_applicability_calculates_autonomous_and_external_publishing_requirements() -> None:
    registry = GovernancePolicyRegistry()
    target = GovernanceTarget(
        target_id="gov_t_1",
        tenant_id="tenant-a",
        target_type="workflow",
        external_ref_id="wf-fin-1",
        name="Autonomous Financial Analysis",
        purpose="Summarize financial reports and publish externally.",
        owner_id="user-1",
        intended_users=("finance_analysts",),
        metadata={
            "autonomy_level": "autonomous",
            "external_publishing": True,
            "sensitive_data": True,
        },
    )
    applicable = calculate_applicable_requirements(target, registry.list_current())
    req_ids = [req.requirement_id for req in applicable]
    assert "GOV-REQ-001" in req_ids
    assert "GOV-REQ-002" in req_ids
    assert "GOV-REQ-003" in req_ids
    assert "GOV-REQ-004" in req_ids
    assert "GOV-REQ-006" in req_ids


def test_decision_engine_blocks_unconditional_approval_when_mandatory_evidence_missing() -> None:
    registry = GovernancePolicyRegistry()
    engine = GovernanceDecisionEngine()
    target = GovernanceTarget(
        target_id="gov_t_2",
        tenant_id="tenant-a",
        target_type="workflow",
        external_ref_id="wf-2",
        name="Workflow 2",
        purpose="Internal analysis",
        owner_id="user-1",
    )
    applicable = calculate_applicable_requirements(target, registry.list_current())
    assessment = GovernanceAssessment(
        assessment_id="assess_1",
        tenant_id="tenant-a",
        target_id="gov_t_2",
        requirement_version=1,
        status="in_progress",
        applicable_requirement_ids=tuple(r.requirement_id for r in applicable),
        satisfied_requirement_ids=("GOV-REQ-001",),
        unsatisfied_requirement_ids=("GOV-REQ-002", "GOV-REQ-003"),
    )

    with pytest.raises(GovernanceDecisionBlockedError) as exc_info:
        engine.validate_decision(
            requested_status="approved",
            assessment=assessment,
            applicable_requirements=applicable,
            rationale="Looks good to me",
        )
    assert "GOV-REQ-002" in exc_info.value.details["missing_mandatory_requirements"]


def test_decision_engine_requires_conditions_for_conditional_approval_and_maps_activation() -> None:
    engine = GovernanceDecisionEngine()
    with pytest.raises(GovernanceDecisionBlockedError):
        engine.validate_decision(
            requested_status="conditionally_approved",
            assessment=None,
            applicable_requirements=(),
            conditions=(),
            rationale="Conditionally approve",
        )

    decision = GovernanceDecision(
        decision_id="dec_1",
        tenant_id="tenant-a",
        target_type="workflow",
        target_id="gov_t_2",
        status="conditionally_approved",
        requirement_version=1,
        evidence_ids=("ev_1",),
        reviewer_id="reviewer-1",
        rationale="Approved for internal staging only.",
        conditions=("internal_only", "require_human_publish_gate"),
    )
    assert engine.activation_status_for_decision(decision) == "restricted"


def test_review_scheduler_detects_overdue_reviews() -> None:
    past = (datetime.now(UTC) - timedelta(days=2)).isoformat()
    future = (datetime.now(UTC) + timedelta(days=10)).isoformat()
    overdue = GovernanceReview(
        review_id="rev_1",
        tenant_id="tenant-a",
        target_id="gov_t_1",
        reviewer_id="rev-user",
        scheduled_for=past,
        completed_at=None,
        status="scheduled",
    )
    upcoming = GovernanceReview(
        review_id="rev_2",
        tenant_id="tenant-a",
        target_id="gov_t_1",
        reviewer_id="rev-user",
        scheduled_for=future,
        completed_at=None,
        status="scheduled",
    )
    assert is_review_overdue(overdue) is True
    assert is_review_overdue(upcoming) is False
