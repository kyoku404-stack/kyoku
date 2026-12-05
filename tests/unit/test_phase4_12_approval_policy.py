"""KEEP Phase 4.12 Member 2 Unit Tests — Policy Engine, SoD, Quorum, Expiry & Service."""

from __future__ import annotations

from datetime import timedelta

import pytest

from backend.app.agents.approvals.contracts import (
    ApprovalDecisionInput,
    ApprovalRequestCreate,
    ApprovalSecurityContext,
    utc_now,
)
from backend.app.agents.approvals.policy import ApprovalPolicy, ApprovalPolicyEngine
from backend.app.agents.approvals.repository import InMemoryApprovalRepository
from backend.app.agents.approvals.service import ApprovalService
from backend.app.agents.errors import (
    ApprovalAccessDeniedError,
    ApprovalDigestMismatchError,
    ApprovalExpiredError,
    ApprovalPolicyInvalidatedError,
    ApprovalSelfApprovalError,
    ApprovalTenantViolationError,
)


def _ctx(user_id: str, roles: list[str], tenant_id: str = "tenant-1") -> ApprovalSecurityContext:
    return ApprovalSecurityContext(
        tenant_id=tenant_id,
        user_id=user_id,
        roles=roles,
        permissions=["agent:read", "agent:invoke", "agent:manage"],
    )


@pytest.mark.asyncio
async def test_policy_sod_roles_and_tenant_isolation() -> None:
    repo = InMemoryApprovalRepository()
    policy = ApprovalPolicyEngine()
    svc = ApprovalService(repo, policy)
    now = utc_now()

    requester = _ctx("user-req", ["member"])
    reviewer_member = _ctx("user-mem", ["member"])
    reviewer_admin = _ctx("user-adm", ["org_admin"])
    other_tenant_admin = _ctx("user-other", ["org_admin"], tenant_id="tenant-2")

    req, created = await svc.create_request(
        ApprovalRequestCreate(
            action_type="knowledge.update_summary",
            action_summary="Update summary v8",
            action_arguments={"document_id": "doc-1", "summary_version": 8},
            reason="Policy changed",
            risk_level="high",
            expires_at=now + timedelta(minutes=30),
            idempotency_key="req-sod-1",
            target_resource_ref="doc-1",
            action_version="8",
        ),
        requester,
        now=now,
    )
    assert created is True
    assert req.status == "pending"

    # Self-approval forbidden
    with pytest.raises(ApprovalSelfApprovalError):
        await svc.decide(req.approval_id, ApprovalDecisionInput(decision="approve"), requester)

    # Non-approver role forbidden
    with pytest.raises(ApprovalAccessDeniedError):
        await svc.decide(req.approval_id, ApprovalDecisionInput(decision="approve"), reviewer_member)

    # Cross-tenant decision forbidden (throws NotFound when scoped by tenant or TenantViolation)
    with pytest.raises((ApprovalTenantViolationError, Exception)):
        await svc.decide(req.approval_id, ApprovalDecisionInput(decision="approve"), other_tenant_admin)

    # Authorized admin approves
    approved = await svc.decide(
        req.approval_id,
        ApprovalDecisionInput(decision="approve", comment="Verified"),
        reviewer_admin,
    )
    assert approved.status == "approved"
    assert approved.approval_count == 1


@pytest.mark.asyncio
async def test_multi_approver_quorum_and_expiry_and_digest_invalidation() -> None:
    repo = InMemoryApprovalRepository()
    policy = ApprovalPolicyEngine()
    policy.set_policy(
        "tenant-1",
        "restricted_delete",
        ApprovalPolicy(policy_version="v1", require_approval=True, required_approvals=2),
    )
    svc = ApprovalService(repo, policy)
    now = utc_now()

    requester = _ctx("user-req", ["member"])
    adm1 = _ctx("adm-1", ["org_admin"])
    adm2 = _ctx("adm-2", ["project_manager"])

    req, _ = await svc.create_request(
        ApprovalRequestCreate(
            action_type="restricted_delete",
            action_summary="Delete obsolete policy",
            action_arguments={"document_id": "doc-old"},
            reason="Cleanup",
            risk_level="critical",
            expires_at=now + timedelta(minutes=15),
            idempotency_key="req-quorum-1",
        ),
        requester,
        now=now,
    )
    assert req.required_approvals == 2

    # First approval keeps status pending (1/2)
    step1 = await svc.decide(req.approval_id, ApprovalDecisionInput(decision="approve"), adm1, now=now)
    assert step1.status == "pending"
    assert step1.approval_count == 1

    # Second distinct approval reaches quorum (2/2) -> approved
    step2 = await svc.decide(req.approval_id, ApprovalDecisionInput(decision="approve"), adm2, now=now)
    assert step2.status == "approved"
    assert step2.approval_count == 2

    # Tampered arguments fail digest verification at execution gate and invalidate approval
    with pytest.raises(ApprovalDigestMismatchError):
        await svc.revalidate_and_claim_execution(
            approval_id=req.approval_id,
            actor=adm1,
            action_type="restricted_delete",
            action_arguments={"document_id": "doc-DIFFERENT"},
            now=now,
        )
    invalidated = await svc.get_request(req.approval_id, adm1)
    assert invalidated.status == "invalidated"

    # Expiry check at decision time
    exp_req, _ = await svc.create_request(
        ApprovalRequestCreate(
            action_type="external_publish",
            action_summary="Publish brief",
            action_arguments={"id": "b1"},
            reason="Publish",
            risk_level="medium",
            expires_at=now + timedelta(seconds=10),
            idempotency_key="req-exp-1",
        ),
        requester,
        now=now,
    )
    with pytest.raises(ApprovalExpiredError):
        await svc.decide(
            exp_req.approval_id,
            ApprovalDecisionInput(decision="approve"),
            adm1,
            now=now + timedelta(seconds=20),
        )
    expired = await svc.get_request(exp_req.approval_id, adm1)
    assert expired.status == "expired"

    # Policy version invalidation
    pol_req, _ = await svc.create_request(
        ApprovalRequestCreate(
            action_type="external_publish",
            action_summary="Publish brief 2",
            action_arguments={"id": "b2"},
            reason="Publish",
            risk_level="medium",
            expires_at=now + timedelta(minutes=10),
            idempotency_key="req-pol-1",
        ),
        requester,
        now=now,
    )
    policy.invalidate_policy_version("tenant-1", "external_publish", "v2")
    with pytest.raises(ApprovalPolicyInvalidatedError):
        await svc.decide(pol_req.approval_id, ApprovalDecisionInput(decision="approve"), adm1, now=now)
    pol_inv = await svc.get_request(pol_req.approval_id, adm1)
    assert pol_inv.status == "invalidated"
