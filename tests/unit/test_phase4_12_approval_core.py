"""KEEP Phase 4.12 Member 1 Unit Tests — Core Contracts, Action Digest, Transitions & Repository."""

from __future__ import annotations

import asyncio
from datetime import timedelta

import pytest

from backend.app.agents.approvals.action_digest import (
    compute_action_digest,
    redact_sensitive_payload,
    verify_action_digest,
)
from backend.app.agents.approvals.contracts import (
    ApprovalAuditEventRecord,
    ApprovalDecisionRecord,
    ApprovalRequestRecord,
    new_approval_id,
    new_audit_event_id,
    new_decision_id,
    utc_now,
)
from backend.app.agents.approvals.repository import InMemoryApprovalRepository
from backend.app.agents.approvals.transitions import validate_transition
from backend.app.agents.errors import (
    ApprovalDuplicateDecisionError,
    ApprovalIdempotencyConflictError,
    ApprovalInvalidTransitionError,
)


def test_action_digest_determinism_and_tamper_detection() -> None:
    d1 = compute_action_digest(
        action_type="knowledge.update_summary",
        action_arguments={"document_id": "doc-123", "summary_version": 8},
        target_resource_ref="doc-123",
        action_version="8",
    )
    # Key order in dict must not change canonical digest
    d2 = compute_action_digest(
        action_type="knowledge.update_summary",
        action_arguments={"summary_version": 8, "document_id": "doc-123"},
        target_resource_ref="doc-123",
        action_version="8",
    )
    assert d1 == d2
    assert verify_action_digest(
        d1,
        action_type="knowledge.update_summary",
        action_arguments={"document_id": "doc-123", "summary_version": 8},
        target_resource_ref="doc-123",
        action_version="8",
    )
    # Mutated argument must fail verification
    assert not verify_action_digest(
        d1,
        action_type="knowledge.update_summary",
        action_arguments={"document_id": "doc-999", "summary_version": 8},
        target_resource_ref="doc-123",
        action_version="8",
    )

    masked = redact_sensitive_payload({"doc": "ok", "api_key": "secret-123", "custom": "val"}, ["custom"])
    assert masked["doc"] == "ok"
    assert masked["api_key"] == "***REDACTED***"
    assert masked["custom"] == "***REDACTED***"


def test_approval_state_machine_transitions() -> None:
    validate_transition("apr_1", "pending", "approved")
    validate_transition("apr_1", "approved", "executing")
    validate_transition("apr_1", "executing", "executed")

    with pytest.raises(ApprovalInvalidTransitionError):
        validate_transition("apr_1", "rejected", "approved")

    with pytest.raises(ApprovalInvalidTransitionError):
        validate_transition("apr_1", "pending", "executed")


@pytest.mark.asyncio
async def test_repository_idempotency_and_concurrent_decisions() -> None:
    repo = InMemoryApprovalRepository()
    now = utc_now()
    digest = compute_action_digest(
        action_type="knowledge.update_summary",
        action_arguments={"document_id": "doc-1"},
    )
    apr_id = new_approval_id()
    req = ApprovalRequestRecord(
        approval_id=apr_id,
        tenant_id="tenant-a",
        requester_id="user-req",
        action_type="knowledge.update_summary",
        action_summary="Update summary",
        action_arguments={"document_id": "doc-1"},
        action_digest=digest,
        policy_version="v1",
        reason="Policy changed",
        idempotency_key="idem-1",
        created_at=now,
        expires_at=now + timedelta(minutes=30),
    )
    audit = ApprovalAuditEventRecord(
        event_id=new_audit_event_id(),
        approval_id=apr_id,
        tenant_id="tenant-a",
        action="approval.created",
        actor_id="user-req",
        to_status="pending",
        action_digest=digest,
        created_at=now,
    )

    stored, created = await repo.create_request(req, audit)
    assert created is True

    # Same idempotency key + same digest returns existing record
    dup, created_dup = await repo.create_request(req, audit)
    assert created_dup is False
    assert dup.approval_id == stored.approval_id

    # Same idempotency key + different digest raises conflict
    bad_req = req.model_copy(update={"approval_id": new_approval_id(), "action_digest": "different"})
    with pytest.raises(ApprovalIdempotencyConflictError):
        await repo.create_request(bad_req, audit)

    # Concurrent decision race: two approvers submit at expected_version=1; only one wins
    d1 = ApprovalDecisionRecord(
        decision_id=new_decision_id(),
        approval_id=apr_id,
        tenant_id="tenant-a",
        approver_id="approver-1",
        decision="approve",
        decided_at=now,
    )
    d2 = ApprovalDecisionRecord(
        decision_id=new_decision_id(),
        approval_id=apr_id,
        tenant_id="tenant-a",
        approver_id="approver-2",
        decision="reject",
        decided_at=now,
    )
    results = await asyncio.gather(
        repo.record_decision(
            approval_id=apr_id,
            tenant_id="tenant-a",
            decision_record=d1,
            expected_version=1,
            new_status="approved",
            decided_at=now,
        ),
        repo.record_decision(
            approval_id=apr_id,
            tenant_id="tenant-a",
            decision_record=d2,
            expected_version=1,
            new_status="rejected",
            decided_at=now,
        ),
        return_exceptions=True,
    )
    successes = [r for r in results if isinstance(r, ApprovalRequestRecord)]
    failures = [r for r in results if isinstance(r, ApprovalInvalidTransitionError)]
    assert len(successes) == 1
    assert len(failures) == 1

    # Duplicate decision by same approver is rejected even if version matches
    apr_id2 = new_approval_id()
    req2 = req.model_copy(
        update={
            "approval_id": apr_id2,
            "idempotency_key": "idem-2",
            "required_approvals": 2,
        }
    )
    await repo.create_request(req2, audit.model_copy(update={"approval_id": apr_id2}))
    await repo.record_decision(
        approval_id=apr_id2,
        tenant_id="tenant-a",
        decision_record=d1.model_copy(update={"approval_id": apr_id2}),
        expected_version=1,
        new_status=None,
    )
    with pytest.raises(ApprovalDuplicateDecisionError):
        await repo.record_decision(
            approval_id=apr_id2,
            tenant_id="tenant-a",
            decision_record=d1.model_copy(update={"approval_id": apr_id2, "decision_id": new_decision_id()}),
            expected_version=2,
            new_status="approved",
        )
