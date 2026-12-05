"""KEEP Phase 4.12 — Approval Repository Interfaces & In-Memory Implementation."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from backend.app.agents.approvals.contracts import (
    ApprovalAuditEventRecord,
    ApprovalDecisionRecord,
    ApprovalExecutionLinkRecord,
    ApprovalMetrics,
    ApprovalNotificationRecord,
    ApprovalRequestRecord,
    new_audit_event_id,
    new_claim_id,
    utc_now,
)
from backend.app.agents.approvals.enums import ApprovalAuditAction
from backend.app.agents.approvals.transitions import validate_transition
from backend.app.agents.errors import (
    ApprovalDuplicateDecisionError,
    ApprovalIdempotencyConflictError,
    ApprovalInvalidTransitionError,
    ApprovalNotFoundError,
)


class BaseApprovalRepository(ABC):
    """Abstract durable storage interface for KEEP HITL approval records."""

    @abstractmethod
    async def create_request(
        self,
        record: ApprovalRequestRecord,
        audit_event: ApprovalAuditEventRecord,
    ) -> tuple[ApprovalRequestRecord, bool]:
        """Persists a new approval request or returns an existing idempotent match.

        Returns `(record, created)` where `created` is False if an identical
        idempotency_key + action_digest already exists for the tenant.
        Raises `ApprovalIdempotencyConflictError` if the same idempotency_key
        is reused with a different `action_digest`.
        """

    @abstractmethod
    async def get_by_id(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> ApprovalRequestRecord | None:
        """Fetches an approval request strictly scoped to `tenant_id`."""

    @abstractmethod
    async def get_for_workflow(
        self,
        workflow_execution_id: str,
        tenant_id: str,
    ) -> ApprovalRequestRecord | None:
        """Fetches the latest approval request associated with a workflow execution."""

    @abstractmethod
    async def list_requests(
        self,
        tenant_id: str,
        *,
        status: str | None = None,
        risk_level: str | None = None,
        action_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ApprovalRequestRecord]:
        """Lists approval requests for a tenant with optional filters."""

    @abstractmethod
    async def record_decision(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        decision_record: ApprovalDecisionRecord,
        expected_version: int,
        new_status: str | None = None,
        decided_at: datetime | None = None,
        audit_events: list[ApprovalAuditEventRecord] | None = None,
    ) -> ApprovalRequestRecord:
        """Atomically records a decision, checks concurrency/duplicates, and transitions status if needed."""

    @abstractmethod
    async def transition_status(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        to_status: str,
        expected_version: int,
        actor_id: str,
        audit_action: str,
        reason: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> ApprovalRequestRecord:
        """Atomically transitions an approval request to `to_status` and logs an audit event."""

    @abstractmethod
    async def claim_execution(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        expected_version: int,
        actor_id: str,
    ) -> tuple[ApprovalRequestRecord, str]:
        """Atomically claims `approved -> executing` and returns `(record, execution_claim_id)`."""

    @abstractmethod
    async def complete_execution(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        execution_claim_id: str,
        to_status: str,
        outcome: dict[str, Any],
        actor_id: str,
        reason: str | None = None,
    ) -> ApprovalRequestRecord:
        """Finalizes an `executing` approval into `executed`, `failed`, or `invalidated`."""

    @abstractmethod
    async def list_audit_events(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> list[ApprovalAuditEventRecord]:
        """Returns append-only audit history for an approval request in chronological order."""

    @abstractmethod
    async def create_notifications(
        self,
        notifications: list[ApprovalNotificationRecord],
    ) -> list[ApprovalNotificationRecord]:
        """Persists notification delivery records."""

    @abstractmethod
    async def list_notifications(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> list[ApprovalNotificationRecord]:
        """Lists notification records for an approval request."""

    @abstractmethod
    async def upsert_execution_link(
        self,
        link: ApprovalExecutionLinkRecord,
    ) -> ApprovalExecutionLinkRecord:
        """Creates or updates an approval-to-execution reconciliation link."""

    @abstractmethod
    async def get_execution_link(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> ApprovalExecutionLinkRecord | None:
        """Retrieves the execution reconciliation link for an approval."""

    @abstractmethod
    async def expire_stale_requests(
        self,
        tenant_id: str,
        *,
        now: datetime | None = None,
    ) -> list[ApprovalRequestRecord]:
        """Transitions pending/approved requests past `expires_at` to `expired`."""

    @abstractmethod
    async def get_metrics(
        self,
        tenant_id: str,
        *,
        now: datetime | None = None,
    ) -> ApprovalMetrics:
        """Computes operational metrics for the tenant's approval inbox."""


class InMemoryApprovalRepository(BaseApprovalRepository):
    """Thread/async-safe in-memory approval repository for unit testing."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._requests: dict[str, ApprovalRequestRecord] = {}
        self._idempotency_index: dict[tuple[str, str], str] = {}
        self._audit_events: dict[str, list[ApprovalAuditEventRecord]] = {}
        self._notifications: dict[str, list[ApprovalNotificationRecord]] = {}
        self._execution_links: dict[str, ApprovalExecutionLinkRecord] = {}

    async def create_request(
        self,
        record: ApprovalRequestRecord,
        audit_event: ApprovalAuditEventRecord,
    ) -> tuple[ApprovalRequestRecord, bool]:
        async with self._lock:
            key = (record.tenant_id, record.idempotency_key)
            existing_id = self._idempotency_index.get(key)
            if existing_id is not None:
                existing = self._requests[existing_id]
                if existing.action_digest != record.action_digest:
                    raise ApprovalIdempotencyConflictError(record.idempotency_key)
                return existing.model_copy(deep=True), False

            stored = record.model_copy(deep=True)
            self._requests[stored.approval_id] = stored
            self._idempotency_index[key] = stored.approval_id
            self._audit_events.setdefault(stored.approval_id, []).append(audit_event.model_copy(deep=True))
            return stored.model_copy(deep=True), True

    async def get_by_id(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> ApprovalRequestRecord | None:
        async with self._lock:
            rec = self._requests.get(approval_id)
            if rec is None or rec.tenant_id != tenant_id:
                return None
            return rec.model_copy(deep=True)

    async def get_for_workflow(
        self,
        workflow_execution_id: str,
        tenant_id: str,
    ) -> ApprovalRequestRecord | None:
        async with self._lock:
            matches = [
                r
                for r in self._requests.values()
                if r.tenant_id == tenant_id and r.workflow_execution_id == workflow_execution_id
            ]
            if not matches:
                return None
            matches.sort(key=lambda r: r.created_at, reverse=True)
            return matches[0].model_copy(deep=True)

    async def list_requests(
        self,
        tenant_id: str,
        *,
        status: str | None = None,
        risk_level: str | None = None,
        action_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ApprovalRequestRecord]:
        async with self._lock:
            items = [r for r in self._requests.values() if r.tenant_id == tenant_id]
            if status:
                items = [r for r in items if r.status == status]
            if risk_level:
                items = [r for r in items if r.risk_level == risk_level]
            if action_type:
                items = [r for r in items if r.action_type == action_type]
            items.sort(key=lambda r: r.created_at, reverse=True)
            return [r.model_copy(deep=True) for r in items[offset : offset + limit]]

    async def record_decision(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        decision_record: ApprovalDecisionRecord,
        expected_version: int,
        new_status: str | None = None,
        decided_at: datetime | None = None,
        audit_events: list[ApprovalAuditEventRecord] | None = None,
    ) -> ApprovalRequestRecord:
        async with self._lock:
            rec = self._requests.get(approval_id)
            if rec is None or rec.tenant_id != tenant_id:
                raise ApprovalNotFoundError(approval_id)
            if rec.version != expected_version:
                raise ApprovalInvalidTransitionError(approval_id, rec.status, new_status or rec.status)
            if any(d.approver_id == decision_record.approver_id for d in rec.decisions):
                raise ApprovalDuplicateDecisionError(approval_id, decision_record.approver_id)

            if new_status and new_status != rec.status:
                validate_transition(approval_id, rec.status, new_status)

            rec.decisions.append(decision_record.model_copy(deep=True))
            if decision_record.decision == "approve":
                rec.approval_count += 1
            else:
                rec.rejection_count += 1

            if new_status:
                rec.status = new_status  # type: ignore[assignment]
            if decided_at is not None:
                rec.decided_at = decided_at
            rec.version += 1

            if audit_events:
                self._audit_events.setdefault(approval_id, []).extend(
                    e.model_copy(deep=True) for e in audit_events
                )
            return rec.model_copy(deep=True)

    async def transition_status(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        to_status: str,
        expected_version: int,
        actor_id: str,
        audit_action: str,
        reason: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> ApprovalRequestRecord:
        async with self._lock:
            rec = self._requests.get(approval_id)
            if rec is None or rec.tenant_id != tenant_id:
                raise ApprovalNotFoundError(approval_id)
            if rec.version != expected_version:
                raise ApprovalInvalidTransitionError(approval_id, rec.status, to_status)
            validate_transition(approval_id, rec.status, to_status)

            from_status = rec.status
            rec.status = to_status  # type: ignore[assignment]
            if to_status in ("expired", "cancelled", "rejected", "approved") and rec.decided_at is None:
                rec.decided_at = utc_now()
            rec.version += 1

            self._audit_events.setdefault(approval_id, []).append(
                ApprovalAuditEventRecord(
                    event_id=new_audit_event_id(),
                    approval_id=approval_id,
                    tenant_id=tenant_id,
                    action=audit_action,
                    actor_id=actor_id,
                    from_status=from_status,
                    to_status=to_status,
                    action_digest=rec.action_digest,
                    reason=reason,
                    details=details or {},
                    created_at=utc_now(),
                )
            )
            return rec.model_copy(deep=True)

    async def claim_execution(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        expected_version: int,
        actor_id: str,
    ) -> tuple[ApprovalRequestRecord, str]:
        async with self._lock:
            rec = self._requests.get(approval_id)
            if rec is None or rec.tenant_id != tenant_id:
                raise ApprovalNotFoundError(approval_id)
            if rec.version != expected_version:
                raise ApprovalInvalidTransitionError(approval_id, rec.status, "executing")
            validate_transition(approval_id, rec.status, "executing")

            claim_id = new_claim_id()
            from_status = rec.status
            rec.status = "executing"
            rec.execution_claim_id = claim_id
            rec.version += 1

            self._audit_events.setdefault(approval_id, []).append(
                ApprovalAuditEventRecord(
                    event_id=new_audit_event_id(),
                    approval_id=approval_id,
                    tenant_id=tenant_id,
                    action=ApprovalAuditAction.EXECUTION_CLAIMED.value,
                    actor_id=actor_id,
                    from_status=from_status,
                    to_status="executing",
                    action_digest=rec.action_digest,
                    reason="Execution claimed idempotently.",
                    details={"execution_claim_id": claim_id},
                    created_at=utc_now(),
                )
            )
            return rec.model_copy(deep=True), claim_id

    async def complete_execution(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        execution_claim_id: str,
        to_status: str,
        outcome: dict[str, Any],
        actor_id: str,
        reason: str | None = None,
    ) -> ApprovalRequestRecord:
        async with self._lock:
            rec = self._requests.get(approval_id)
            if rec is None or rec.tenant_id != tenant_id:
                raise ApprovalNotFoundError(approval_id)
            if rec.execution_claim_id != execution_claim_id:
                raise ApprovalInvalidTransitionError(approval_id, rec.status, to_status)
            validate_transition(approval_id, rec.status, to_status)

            from_status = rec.status
            rec.status = to_status  # type: ignore[assignment]
            rec.execution_outcome = outcome
            rec.executed_at = utc_now()
            rec.version += 1

            audit_action = (
                ApprovalAuditAction.EXECUTION_SUCCEEDED.value
                if to_status == "executed"
                else ApprovalAuditAction.EXECUTION_FAILED.value
            )
            self._audit_events.setdefault(approval_id, []).append(
                ApprovalAuditEventRecord(
                    event_id=new_audit_event_id(),
                    approval_id=approval_id,
                    tenant_id=tenant_id,
                    action=audit_action,
                    actor_id=actor_id,
                    from_status=from_status,
                    to_status=to_status,
                    action_digest=rec.action_digest,
                    reason=reason,
                    details={"execution_claim_id": execution_claim_id},
                    created_at=utc_now(),
                )
            )
            return rec.model_copy(deep=True)

    async def list_audit_events(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> list[ApprovalAuditEventRecord]:
        async with self._lock:
            rec = self._requests.get(approval_id)
            if rec is None or rec.tenant_id != tenant_id:
                raise ApprovalNotFoundError(approval_id)
            return [e.model_copy(deep=True) for e in self._audit_events.get(approval_id, [])]

    async def create_notifications(
        self,
        notifications: list[ApprovalNotificationRecord],
    ) -> list[ApprovalNotificationRecord]:
        async with self._lock:
            stored: list[ApprovalNotificationRecord] = []
            for n in notifications:
                copy_n = n.model_copy(deep=True)
                self._notifications.setdefault(copy_n.approval_id, []).append(copy_n)
                stored.append(copy_n.model_copy(deep=True))
            return stored

    async def list_notifications(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> list[ApprovalNotificationRecord]:
        async with self._lock:
            return [
                n.model_copy(deep=True)
                for n in self._notifications.get(approval_id, [])
                if n.tenant_id == tenant_id
            ]

    async def upsert_execution_link(
        self,
        link: ApprovalExecutionLinkRecord,
    ) -> ApprovalExecutionLinkRecord:
        async with self._lock:
            copy_link = link.model_copy(deep=True)
            self._execution_links[copy_link.approval_id] = copy_link
            return copy_link.model_copy(deep=True)

    async def get_execution_link(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> ApprovalExecutionLinkRecord | None:
        async with self._lock:
            link = self._execution_links.get(approval_id)
            if link is None or link.tenant_id != tenant_id:
                return None
            return link.model_copy(deep=True)

    async def expire_stale_requests(
        self,
        tenant_id: str,
        *,
        now: datetime | None = None,
    ) -> list[ApprovalRequestRecord]:
        ref_now = now or utc_now()
        expired: list[ApprovalRequestRecord] = []
        async with self._lock:
            for rec in self._requests.values():
                if (
                    rec.tenant_id == tenant_id
                    and rec.status in ("pending", "approved")
                    and rec.expires_at <= ref_now
                ):
                    from_status = rec.status
                    rec.status = "expired"
                    rec.decided_at = rec.decided_at or ref_now
                    rec.version += 1
                    self._audit_events.setdefault(rec.approval_id, []).append(
                        ApprovalAuditEventRecord(
                            event_id=new_audit_event_id(),
                            approval_id=rec.approval_id,
                            tenant_id=tenant_id,
                            action=ApprovalAuditAction.EXPIRED.value,
                            actor_id="system:expiry_sweeper",
                            from_status=from_status,
                            to_status="expired",
                            action_digest=rec.action_digest,
                            reason="Approval deadline elapsed.",
                            details={},
                            created_at=ref_now,
                        )
                    )
                    expired.append(rec.model_copy(deep=True))
        return expired

    async def get_metrics(
        self,
        tenant_id: str,
        *,
        now: datetime | None = None,
    ) -> ApprovalMetrics:
        ref_now = now or utc_now()
        async with self._lock:
            items = [r for r in self._requests.values() if r.tenant_id == tenant_id]
            counts: dict[str, int] = {}
            latencies: list[float] = []
            pending_ages: list[float] = []
            for r in items:
                counts[r.status] = counts.get(r.status, 0) + 1
                if r.decided_at is not None:
                    latencies.append(max(0.0, (r.decided_at - r.created_at).total_seconds()))
                if r.status == "pending":
                    pending_ages.append(max(0.0, (ref_now - r.created_at).total_seconds()))

            return ApprovalMetrics(
                tenant_id=tenant_id,
                total_requests=len(items),
                pending_count=counts.get("pending", 0),
                approved_count=counts.get("approved", 0),
                rejected_count=counts.get("rejected", 0),
                expired_count=counts.get("expired", 0),
                cancelled_count=counts.get("cancelled", 0),
                executing_count=counts.get("executing", 0),
                executed_count=counts.get("executed", 0),
                failed_count=counts.get("failed", 0),
                invalidated_count=counts.get("invalidated", 0),
                avg_decision_latency_seconds=round(sum(latencies) / len(latencies), 3) if latencies else 0.0,
                oldest_pending_age_seconds=round(max(pending_ages), 3) if pending_ages else 0.0,
            )
