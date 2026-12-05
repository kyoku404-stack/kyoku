"""KEEP Phase 4.12 — Approval Repository Interfaces & In-Memory Implementation."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import UTC, datetime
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
from backend.app.models.agent_approvals import (
    ApprovalAuditEventModel,
    ApprovalDecisionModel,
    ApprovalExecutionLinkModel,
    ApprovalNotificationModel,
    ApprovalRequestModel,
)
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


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


class SqlAlchemyApprovalRepository(BaseApprovalRepository):
    """PostgreSQL/SQLAlchemy-backed authoritative HITL approval repository."""

    def __init__(self, session_factory: Callable[[], AsyncSession]) -> None:
        self._session_factory = session_factory

    @staticmethod
    def _to_decision_record(row: ApprovalDecisionModel) -> ApprovalDecisionRecord:
        return ApprovalDecisionRecord(
            decision_id=row.decision_id,
            approval_id=row.approval_id,
            tenant_id=row.tenant_id,
            approver_id=row.approver_id,
            decision=row.decision,  # type: ignore[arg-type]
            comment=row.comment,
            decided_at=_ensure_utc(row.decided_at) or utc_now(),
        )

    @classmethod
    def _to_request_record(
        cls,
        row: ApprovalRequestModel,
        decisions: list[ApprovalDecisionModel],
    ) -> ApprovalRequestRecord:
        decision_records = [cls._to_decision_record(d) for d in decisions]
        approval_count = sum(1 for d in decision_records if d.decision == "approve")
        rejection_count = sum(1 for d in decision_records if d.decision == "reject")
        return ApprovalRequestRecord(
            approval_id=row.approval_id,
            tenant_id=row.tenant_id,
            requester_id=row.requester_id,
            workflow_execution_id=row.workflow_execution_id,
            tool_call_id=row.tool_call_id,
            action_type=row.action_type,
            action_summary=row.action_summary,
            action_arguments=dict(row.action_payload or {}),
            action_digest=row.action_digest,
            policy_version=row.policy_version,
            status=row.status,  # type: ignore[arg-type]
            risk_level=row.risk_level,  # type: ignore[arg-type]
            required_approvals=row.required_approvals,
            approval_count=approval_count,
            rejection_count=rejection_count,
            allowed_approver_roles=list(row.allowed_approver_roles or []),
            evidence_refs=list(row.evidence_refs or []),
            reason=row.reason,
            target_resource_ref=row.target_resource_ref,
            action_version=row.action_version,
            idempotency_key=row.idempotency_key,
            version=row.version,
            execution_claim_id=row.execution_claim_id,
            execution_outcome=dict(row.execution_outcome) if row.execution_outcome is not None else None,
            created_at=_ensure_utc(row.created_at) or utc_now(),
            expires_at=_ensure_utc(row.expires_at) or utc_now(),
            decided_at=_ensure_utc(row.decided_at),
            executed_at=_ensure_utc(row.executed_at),
            decisions=decision_records,
        )

    async def _load_decisions(
        self,
        session: AsyncSession,
        approval_ids: list[str],
    ) -> dict[str, list[ApprovalDecisionModel]]:
        if not approval_ids:
            return {}
        res = await session.execute(
            select(ApprovalDecisionModel)
            .where(ApprovalDecisionModel.approval_id.in_(approval_ids))
            .order_by(ApprovalDecisionModel.decided_at.asc())
        )
        grouped: dict[str, list[ApprovalDecisionModel]] = {}
        for d in res.scalars().all():
            grouped.setdefault(d.approval_id, []).append(d)
        return grouped

    async def create_request(
        self,
        record: ApprovalRequestRecord,
        audit_event: ApprovalAuditEventRecord,
    ) -> tuple[ApprovalRequestRecord, bool]:
        async with self._session_factory() as session:
            existing_res = await session.execute(
                select(ApprovalRequestModel).where(
                    ApprovalRequestModel.tenant_id == record.tenant_id,
                    ApprovalRequestModel.idempotency_key == record.idempotency_key,
                )
            )
            existing = existing_res.scalar_one_or_none()
            if existing is not None:
                if existing.action_digest != record.action_digest:
                    raise ApprovalIdempotencyConflictError(record.idempotency_key)
                decisions = (await self._load_decisions(session, [existing.approval_id])).get(existing.approval_id, [])
                return self._to_request_record(existing, decisions), False

            row = ApprovalRequestModel(
                approval_id=record.approval_id,
                tenant_id=record.tenant_id,
                requester_id=record.requester_id,
                workflow_execution_id=record.workflow_execution_id,
                tool_call_id=record.tool_call_id,
                action_type=record.action_type,
                action_summary=record.action_summary,
                action_digest=record.action_digest,
                action_payload=dict(record.action_arguments),
                evidence_refs=list(record.evidence_refs),
                reason=record.reason,
                risk_level=record.risk_level,
                policy_version=record.policy_version,
                status=record.status,
                required_approvals=record.required_approvals,
                allowed_approver_roles=list(record.allowed_approver_roles),
                target_resource_ref=record.target_resource_ref,
                action_version=record.action_version,
                idempotency_key=record.idempotency_key,
                version=record.version,
                execution_claim_id=record.execution_claim_id,
                execution_outcome=record.execution_outcome,
                created_at=record.created_at,
                expires_at=record.expires_at,
                decided_at=record.decided_at,
                executed_at=record.executed_at,
            )
            audit_row = ApprovalAuditEventModel(
                event_id=audit_event.event_id,
                approval_id=audit_event.approval_id,
                tenant_id=audit_event.tenant_id,
                action=audit_event.action,
                actor_id=audit_event.actor_id,
                from_status=audit_event.from_status,
                to_status=audit_event.to_status,
                action_digest=audit_event.action_digest,
                reason=audit_event.reason,
                details=dict(audit_event.details),
                created_at=audit_event.created_at,
            )
            session.add(row)
            session.add(audit_row)
            try:
                await session.commit()
            except IntegrityError as exc:
                await session.rollback()
                # Re-check idempotency race
                retry_res = await session.execute(
                    select(ApprovalRequestModel).where(
                        ApprovalRequestModel.tenant_id == record.tenant_id,
                        ApprovalRequestModel.idempotency_key == record.idempotency_key,
                    )
                )
                retry_existing = retry_res.scalar_one_or_none()
                if retry_existing is not None:
                    if retry_existing.action_digest != record.action_digest:
                        raise ApprovalIdempotencyConflictError(record.idempotency_key) from exc
                    decisions = (await self._load_decisions(session, [retry_existing.approval_id])).get(
                        retry_existing.approval_id, []
                    )
                    return self._to_request_record(retry_existing, decisions), False
                raise
            await session.refresh(row)
            return self._to_request_record(row, []), True

    async def get_by_id(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> ApprovalRequestRecord | None:
        async with self._session_factory() as session:
            res = await session.execute(
                select(ApprovalRequestModel).where(
                    ApprovalRequestModel.approval_id == approval_id,
                    ApprovalRequestModel.tenant_id == tenant_id,
                )
            )
            row = res.scalar_one_or_none()
            if row is None:
                return None
            decisions = (await self._load_decisions(session, [row.approval_id])).get(row.approval_id, [])
            return self._to_request_record(row, decisions)

    async def get_for_workflow(
        self,
        workflow_execution_id: str,
        tenant_id: str,
    ) -> ApprovalRequestRecord | None:
        async with self._session_factory() as session:
            res = await session.execute(
                select(ApprovalRequestModel)
                .where(
                    ApprovalRequestModel.workflow_execution_id == workflow_execution_id,
                    ApprovalRequestModel.tenant_id == tenant_id,
                )
                .order_by(ApprovalRequestModel.created_at.desc())
                .limit(1)
            )
            row = res.scalar_one_or_none()
            if row is None:
                return None
            decisions = (await self._load_decisions(session, [row.approval_id])).get(row.approval_id, [])
            return self._to_request_record(row, decisions)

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
        async with self._session_factory() as session:
            stmt = select(ApprovalRequestModel).where(ApprovalRequestModel.tenant_id == tenant_id)
            if status:
                stmt = stmt.where(ApprovalRequestModel.status == status)
            if risk_level:
                stmt = stmt.where(ApprovalRequestModel.risk_level == risk_level)
            if action_type:
                stmt = stmt.where(ApprovalRequestModel.action_type == action_type)
            stmt = stmt.order_by(ApprovalRequestModel.created_at.desc()).offset(offset).limit(limit)
            rows = list((await session.execute(stmt)).scalars().all())
            decisions_map = await self._load_decisions(session, [r.approval_id for r in rows])
            return [self._to_request_record(r, decisions_map.get(r.approval_id, [])) for r in rows]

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
        async with self._session_factory() as session:
            res = await session.execute(
                select(ApprovalRequestModel).where(
                    ApprovalRequestModel.approval_id == approval_id,
                    ApprovalRequestModel.tenant_id == tenant_id,
                )
            )
            row = res.scalar_one_or_none()
            if row is None:
                raise ApprovalNotFoundError(approval_id)
            if row.version != expected_version:
                raise ApprovalInvalidTransitionError(approval_id, row.status, new_status or row.status)
            if new_status and new_status != row.status:
                validate_transition(approval_id, row.status, new_status)

            existing_decisions = (await self._load_decisions(session, [approval_id])).get(approval_id, [])
            if any(d.approver_id == decision_record.approver_id for d in existing_decisions):
                raise ApprovalDuplicateDecisionError(approval_id, decision_record.approver_id)

            update_values: dict[str, Any] = {"version": expected_version + 1}
            if new_status:
                update_values["status"] = new_status
            if decided_at is not None:
                update_values["decided_at"] = decided_at

            upd_res = await session.execute(
                update(ApprovalRequestModel)
                .where(
                    ApprovalRequestModel.approval_id == approval_id,
                    ApprovalRequestModel.tenant_id == tenant_id,
                    ApprovalRequestModel.version == expected_version,
                )
                .values(**update_values)
            )
            if getattr(upd_res, "rowcount", 0) == 0:
                await session.rollback()
                raise ApprovalInvalidTransitionError(approval_id, row.status, new_status or row.status)

            session.add(
                ApprovalDecisionModel(
                    decision_id=decision_record.decision_id,
                    approval_id=approval_id,
                    tenant_id=tenant_id,
                    approver_id=decision_record.approver_id,
                    decision=decision_record.decision,
                    comment=decision_record.comment,
                    decided_at=decision_record.decided_at,
                )
            )
            for ev in audit_events or []:
                session.add(
                    ApprovalAuditEventModel(
                        event_id=ev.event_id,
                        approval_id=ev.approval_id,
                        tenant_id=ev.tenant_id,
                        action=ev.action,
                        actor_id=ev.actor_id,
                        from_status=ev.from_status,
                        to_status=ev.to_status,
                        action_digest=ev.action_digest,
                        reason=ev.reason,
                        details=dict(ev.details),
                        created_at=ev.created_at,
                    )
                )
            try:
                await session.commit()
            except IntegrityError as exc:
                await session.rollback()
                raise ApprovalDuplicateDecisionError(approval_id, decision_record.approver_id) from exc

            refreshed = (
                await session.execute(
                    select(ApprovalRequestModel).where(ApprovalRequestModel.approval_id == approval_id)
                )
            ).scalar_one()
            decisions = (await self._load_decisions(session, [approval_id])).get(approval_id, [])
            return self._to_request_record(refreshed, decisions)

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
        async with self._session_factory() as session:
            row = (
                await session.execute(
                    select(ApprovalRequestModel).where(
                        ApprovalRequestModel.approval_id == approval_id,
                        ApprovalRequestModel.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                raise ApprovalNotFoundError(approval_id)
            if row.version != expected_version:
                raise ApprovalInvalidTransitionError(approval_id, row.status, to_status)
            validate_transition(approval_id, row.status, to_status)

            now = utc_now()
            from_status = row.status
            upd_vals: dict[str, Any] = {"status": to_status, "version": expected_version + 1}
            if to_status in ("expired", "cancelled", "rejected", "approved") and row.decided_at is None:
                upd_vals["decided_at"] = now

            upd_res = await session.execute(
                update(ApprovalRequestModel)
                .where(
                    ApprovalRequestModel.approval_id == approval_id,
                    ApprovalRequestModel.tenant_id == tenant_id,
                    ApprovalRequestModel.version == expected_version,
                )
                .values(**upd_vals)
            )
            if getattr(upd_res, "rowcount", 0) == 0:
                await session.rollback()
                raise ApprovalInvalidTransitionError(approval_id, from_status, to_status)

            session.add(
                ApprovalAuditEventModel(
                    event_id=new_audit_event_id(),
                    approval_id=approval_id,
                    tenant_id=tenant_id,
                    action=audit_action,
                    actor_id=actor_id,
                    from_status=from_status,
                    to_status=to_status,
                    action_digest=row.action_digest,
                    reason=reason,
                    details=dict(details or {}),
                    created_at=now,
                )
            )
            await session.commit()
            refreshed = (
                await session.execute(
                    select(ApprovalRequestModel).where(ApprovalRequestModel.approval_id == approval_id)
                )
            ).scalar_one()
            decisions = (await self._load_decisions(session, [approval_id])).get(approval_id, [])
            return self._to_request_record(refreshed, decisions)

    async def claim_execution(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        expected_version: int,
        actor_id: str,
    ) -> tuple[ApprovalRequestRecord, str]:
        async with self._session_factory() as session:
            row = (
                await session.execute(
                    select(ApprovalRequestModel).where(
                        ApprovalRequestModel.approval_id == approval_id,
                        ApprovalRequestModel.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                raise ApprovalNotFoundError(approval_id)
            if row.version != expected_version:
                raise ApprovalInvalidTransitionError(approval_id, row.status, "executing")
            validate_transition(approval_id, row.status, "executing")

            claim_id = new_claim_id()
            from_status = row.status
            now = utc_now()
            upd_res = await session.execute(
                update(ApprovalRequestModel)
                .where(
                    ApprovalRequestModel.approval_id == approval_id,
                    ApprovalRequestModel.tenant_id == tenant_id,
                    ApprovalRequestModel.version == expected_version,
                )
                .values(status="executing", execution_claim_id=claim_id, version=expected_version + 1)
            )
            if getattr(upd_res, "rowcount", 0) == 0:
                await session.rollback()
                raise ApprovalInvalidTransitionError(approval_id, from_status, "executing")

            session.add(
                ApprovalAuditEventModel(
                    event_id=new_audit_event_id(),
                    approval_id=approval_id,
                    tenant_id=tenant_id,
                    action=ApprovalAuditAction.EXECUTION_CLAIMED.value,
                    actor_id=actor_id,
                    from_status=from_status,
                    to_status="executing",
                    action_digest=row.action_digest,
                    reason="Execution claimed idempotently.",
                    details={"execution_claim_id": claim_id},
                    created_at=now,
                )
            )
            await session.commit()
            refreshed = (
                await session.execute(
                    select(ApprovalRequestModel).where(ApprovalRequestModel.approval_id == approval_id)
                )
            ).scalar_one()
            decisions = (await self._load_decisions(session, [approval_id])).get(approval_id, [])
            return self._to_request_record(refreshed, decisions), claim_id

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
        async with self._session_factory() as session:
            row = (
                await session.execute(
                    select(ApprovalRequestModel).where(
                        ApprovalRequestModel.approval_id == approval_id,
                        ApprovalRequestModel.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                raise ApprovalNotFoundError(approval_id)
            if row.execution_claim_id != execution_claim_id:
                raise ApprovalInvalidTransitionError(approval_id, row.status, to_status)
            validate_transition(approval_id, row.status, to_status)

            now = utc_now()
            from_status = row.status
            upd_res = await session.execute(
                update(ApprovalRequestModel)
                .where(
                    ApprovalRequestModel.approval_id == approval_id,
                    ApprovalRequestModel.tenant_id == tenant_id,
                    ApprovalRequestModel.execution_claim_id == execution_claim_id,
                )
                .values(
                    status=to_status,
                    execution_outcome=dict(outcome),
                    executed_at=now,
                    version=row.version + 1,
                )
            )
            if getattr(upd_res, "rowcount", 0) == 0:
                await session.rollback()
                raise ApprovalInvalidTransitionError(approval_id, from_status, to_status)

            audit_action = (
                ApprovalAuditAction.EXECUTION_SUCCEEDED.value
                if to_status == "executed"
                else ApprovalAuditAction.EXECUTION_FAILED.value
            )
            session.add(
                ApprovalAuditEventModel(
                    event_id=new_audit_event_id(),
                    approval_id=approval_id,
                    tenant_id=tenant_id,
                    action=audit_action,
                    actor_id=actor_id,
                    from_status=from_status,
                    to_status=to_status,
                    action_digest=row.action_digest,
                    reason=reason,
                    details={"execution_claim_id": execution_claim_id},
                    created_at=now,
                )
            )
            await session.commit()
            refreshed = (
                await session.execute(
                    select(ApprovalRequestModel).where(ApprovalRequestModel.approval_id == approval_id)
                )
            ).scalar_one()
            decisions = (await self._load_decisions(session, [approval_id])).get(approval_id, [])
            return self._to_request_record(refreshed, decisions)

    async def list_audit_events(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> list[ApprovalAuditEventRecord]:
        async with self._session_factory() as session:
            exists = (
                await session.execute(
                    select(ApprovalRequestModel.approval_id).where(
                        ApprovalRequestModel.approval_id == approval_id,
                        ApprovalRequestModel.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if exists is None:
                raise ApprovalNotFoundError(approval_id)

            res = await session.execute(
                select(ApprovalAuditEventModel)
                .where(
                    ApprovalAuditEventModel.approval_id == approval_id,
                    ApprovalAuditEventModel.tenant_id == tenant_id,
                )
                .order_by(ApprovalAuditEventModel.created_at.asc())
            )
            return [
                ApprovalAuditEventRecord(
                    event_id=e.event_id,
                    approval_id=e.approval_id,
                    tenant_id=e.tenant_id,
                    action=e.action,
                    actor_id=e.actor_id,
                    from_status=e.from_status,
                    to_status=e.to_status,
                    action_digest=e.action_digest,
                    reason=e.reason,
                    details=dict(e.details or {}),
                    created_at=_ensure_utc(e.created_at) or utc_now(),
                )
                for e in res.scalars().all()
            ]

    async def create_notifications(
        self,
        notifications: list[ApprovalNotificationRecord],
    ) -> list[ApprovalNotificationRecord]:
        async with self._session_factory() as session:
            for n in notifications:
                session.add(
                    ApprovalNotificationModel(
                        notification_id=n.notification_id,
                        approval_id=n.approval_id,
                        tenant_id=n.tenant_id,
                        recipient_id=n.recipient_id,
                        recipient_role=n.recipient_role,
                        channel=n.channel,
                        status=n.status,
                        delivered_at=n.delivered_at,
                        created_at=n.created_at,
                    )
                )
            await session.commit()
            return [n.model_copy(deep=True) for n in notifications]

    async def list_notifications(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> list[ApprovalNotificationRecord]:
        async with self._session_factory() as session:
            res = await session.execute(
                select(ApprovalNotificationModel)
                .where(
                    ApprovalNotificationModel.approval_id == approval_id,
                    ApprovalNotificationModel.tenant_id == tenant_id,
                )
                .order_by(ApprovalNotificationModel.created_at.asc())
            )
            return [
                ApprovalNotificationRecord(
                    notification_id=n.notification_id,
                    approval_id=n.approval_id,
                    tenant_id=n.tenant_id,
                    recipient_id=n.recipient_id,
                    recipient_role=n.recipient_role,
                    channel=n.channel,
                    status=n.status,  # type: ignore[arg-type]
                    delivered_at=_ensure_utc(n.delivered_at),
                    created_at=_ensure_utc(n.created_at) or utc_now(),
                )
                for n in res.scalars().all()
            ]

    async def upsert_execution_link(
        self,
        link: ApprovalExecutionLinkRecord,
    ) -> ApprovalExecutionLinkRecord:
        async with self._session_factory() as session:
            existing = (
                await session.execute(
                    select(ApprovalExecutionLinkModel).where(
                        ApprovalExecutionLinkModel.approval_id == link.approval_id,
                        ApprovalExecutionLinkModel.tenant_id == link.tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if existing is None:
                session.add(
                    ApprovalExecutionLinkModel(
                        link_id=link.link_id,
                        approval_id=link.approval_id,
                        tenant_id=link.tenant_id,
                        workflow_execution_id=link.workflow_execution_id,
                        tool_call_id=link.tool_call_id,
                        execution_claim_id=link.execution_claim_id,
                        reconciliation_status=link.reconciliation_status,
                        external_ref=link.external_ref,
                        created_at=link.created_at,
                        updated_at=link.updated_at,
                    )
                )
            else:
                existing.workflow_execution_id = link.workflow_execution_id
                existing.tool_call_id = link.tool_call_id
                existing.execution_claim_id = link.execution_claim_id
                existing.reconciliation_status = link.reconciliation_status
                existing.external_ref = link.external_ref
                existing.updated_at = link.updated_at
            await session.commit()
            return link.model_copy(deep=True)

    async def get_execution_link(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> ApprovalExecutionLinkRecord | None:
        async with self._session_factory() as session:
            row = (
                await session.execute(
                    select(ApprovalExecutionLinkModel).where(
                        ApprovalExecutionLinkModel.approval_id == approval_id,
                        ApprovalExecutionLinkModel.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                return None
            return ApprovalExecutionLinkRecord(
                link_id=row.link_id,
                approval_id=row.approval_id,
                tenant_id=row.tenant_id,
                workflow_execution_id=row.workflow_execution_id,
                tool_call_id=row.tool_call_id,
                execution_claim_id=row.execution_claim_id,
                reconciliation_status=row.reconciliation_status,  # type: ignore[arg-type]
                external_ref=row.external_ref,
                created_at=_ensure_utc(row.created_at) or utc_now(),
                updated_at=_ensure_utc(row.updated_at) or utc_now(),
            )

    async def expire_stale_requests(
        self,
        tenant_id: str,
        *,
        now: datetime | None = None,
    ) -> list[ApprovalRequestRecord]:
        ref_now = now or utc_now()
        async with self._session_factory() as session:
            rows = list(
                (
                    await session.execute(
                        select(ApprovalRequestModel).where(
                            ApprovalRequestModel.tenant_id == tenant_id,
                            ApprovalRequestModel.status.in_(("pending", "approved")),
                            ApprovalRequestModel.expires_at <= ref_now,
                        )
                    )
                )
                .scalars()
                .all()
            )
            expired_records: list[ApprovalRequestRecord] = []
            for row in rows:
                from_status = row.status
                row.status = "expired"
                if row.decided_at is None:
                    row.decided_at = ref_now
                row.version += 1
                session.add(
                    ApprovalAuditEventModel(
                        event_id=new_audit_event_id(),
                        approval_id=row.approval_id,
                        tenant_id=tenant_id,
                        action=ApprovalAuditAction.EXPIRED.value,
                        actor_id="system:expiry_sweeper",
                        from_status=from_status,
                        to_status="expired",
                        action_digest=row.action_digest,
                        reason="Approval deadline elapsed.",
                        details={},
                        created_at=ref_now,
                    )
                )
            if rows:
                await session.commit()
                decisions_map = await self._load_decisions(session, [r.approval_id for r in rows])
                expired_records = [self._to_request_record(r, decisions_map.get(r.approval_id, [])) for r in rows]
            return expired_records

    async def get_metrics(
        self,
        tenant_id: str,
        *,
        now: datetime | None = None,
    ) -> ApprovalMetrics:
        ref_now = now or utc_now()
        async with self._session_factory() as session:
            rows = list(
                (
                    await session.execute(
                        select(ApprovalRequestModel).where(ApprovalRequestModel.tenant_id == tenant_id)
                    )
                )
                .scalars()
                .all()
            )
            counts: dict[str, int] = {}
            latencies: list[float] = []
            pending_ages: list[float] = []
            for r in rows:
                counts[r.status] = counts.get(r.status, 0) + 1
                created_at = _ensure_utc(r.created_at) or ref_now
                decided_at = _ensure_utc(r.decided_at)
                if decided_at is not None:
                    latencies.append(max(0.0, (decided_at - created_at).total_seconds()))
                if r.status == "pending":
                    pending_ages.append(max(0.0, (ref_now - created_at).total_seconds()))

            return ApprovalMetrics(
                tenant_id=tenant_id,
                total_requests=len(rows),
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
