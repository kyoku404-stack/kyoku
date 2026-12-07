"""Unit tests for Phase 4.16 Member 3: Compliance evidence validation, mapping & activation guard."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from backend.app.agents.compliance import (
    EvidenceReference,
    map_evidence_to_requirements,
    validate_evidence_reference,
)
from backend.app.agents.errors import (
    GovernanceActivationDeniedError,
    GovernanceTenantMismatchError,
)
from backend.app.agents.governance import (
    GovernanceActivationGuard,
    GovernanceDecision,
    GovernancePolicyRegistry,
    GovernanceTarget,
)


def test_evidence_validation_rejects_cross_tenant_and_marks_stale() -> None:
    now = datetime.now(UTC)
    cross_tenant = EvidenceReference(
        evidence_id="ev_1",
        tenant_id="tenant-b",
        source_type="evaluation",
        source_record_id="run_1",
        requirement_id="GOV-REQ-002",
        source_version="1",
        status="pending_verification",
        collected_at=now.isoformat(),
    )
    with pytest.raises(GovernanceTenantMismatchError):
        validate_evidence_reference(cross_tenant, expected_tenant_id="tenant-a")

    outdated = EvidenceReference(
        evidence_id="ev_2",
        tenant_id="tenant-a",
        source_type="evaluation",
        source_record_id="run_2",
        requirement_id="GOV-REQ-002",
        source_version="1",
        status="verified",
        collected_at=(now - timedelta(days=120)).isoformat(),
    )
    result = validate_evidence_reference(outdated, expected_tenant_id="tenant-a", max_age_days=90)
    assert result.valid is False
    assert result.stale is True
    assert result.status == "stale"


def test_missing_evidence_is_reported_as_unknown_not_failed_or_passed() -> None:
    registry = GovernancePolicyRegistry()
    reqs = [registry.get_latest("GOV-REQ-002"), registry.get_latest("GOV-REQ-003")]
    assert reqs[0] is not None and reqs[1] is not None
    ev = EvidenceReference(
        evidence_id="ev_3",
        tenant_id="tenant-a",
        source_type="evaluation",
        source_record_id="run_3",
        requirement_id="GOV-REQ-002",
        source_version="1",
        status="verified",
        collected_at=datetime.now(UTC).isoformat(),
    )
    satisfied, unsatisfied, findings = map_evidence_to_requirements(reqs, [ev])
    assert satisfied == ["GOV-REQ-002"]
    assert unsatisfied == ["GOV-REQ-003"]
    assert findings[0]["status"] == "unknown"


def test_activation_guard_enforces_suspension_and_conditional_restrictions() -> None:
    target = GovernanceTarget(
        target_id="gov_t_1",
        tenant_id="tenant-a",
        target_type="workflow",
        external_ref_id="wf-fin",
        name="Financial Workflow",
        purpose="Analysis",
        owner_id="u1",
        activation_status="restricted",
    )
    conditional_decision = GovernanceDecision(
        decision_id="dec_1",
        tenant_id="tenant-a",
        target_type="workflow",
        target_id="gov_t_1",
        status="conditionally_approved",
        requirement_version=1,
        evidence_ids=("ev_1",),
        reviewer_id="rev_1",
        rationale="Internal only",
        conditions=("internal_only",),
    )
    # Allowed internally
    GovernanceActivationGuard.check_activation(
        target=target,
        latest_decision=conditional_decision,
        operation_context={"external_publishing": False},
    )
    # Blocked for external publishing
    with pytest.raises(GovernanceActivationDeniedError):
        GovernanceActivationGuard.check_activation(
            target=target,
            latest_decision=conditional_decision,
            operation_context={"external_publishing": True},
        )

    suspended_target = GovernanceTarget(
        target_id="gov_t_1",
        tenant_id="tenant-a",
        target_type="workflow",
        external_ref_id="wf-fin",
        name="Financial Workflow",
        purpose="Analysis",
        owner_id="u1",
        activation_status="suspended",
    )
    with pytest.raises(GovernanceActivationDeniedError):
        GovernanceActivationGuard.check_activation(
            target=suspended_target,
            latest_decision=conditional_decision,
            operation_context={"external_publishing": False},
        )
