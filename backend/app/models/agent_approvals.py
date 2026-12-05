"""KEEP Phase 4.12 — Human-in-the-Loop (HITL) & Approval System SQLAlchemy ORM Models.

Persists:
- `approval_requests`
- `approval_decisions`
- `approval_audit_events`
- `approval_notifications`
- `approval_execution_links`
"""

from __future__ import annotations

import datetime
from typing import Any

from backend.app.db.base import Base, UUIDPrimaryKeyMixin
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column


def _utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


class ApprovalRequestModel(Base, UUIDPrimaryKeyMixin):
    """Authoritative durable approval request record."""

    __tablename__ = "approval_requests"
    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key", name="uq_approval_requests_tenant_idempotency"),
        CheckConstraint("required_approvals >= 1", name="ck_approval_requests_required_approvals_pos"),
        Index("ix_approval_requests_tenant_status", "tenant_id", "status"),
        Index("ix_approval_requests_tenant_created", "tenant_id", "created_at"),
        Index("ix_approval_requests_pending_expiry", "status", "expires_at"),
    )

    approval_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    requester_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    workflow_execution_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    tool_call_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    action_type: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    action_summary: Mapped[str] = mapped_column(Text, nullable=False)
    action_digest: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    action_payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    evidence_refs: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(32), default="medium", nullable=False)
    policy_version: Mapped[str] = mapped_column(String(64), default="v1", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True, nullable=False)
    required_approvals: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    allowed_approver_roles: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    target_resource_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    action_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    execution_claim_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    execution_outcome: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    decided_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    executed_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ApprovalDecisionModel(Base, UUIDPrimaryKeyMixin):
    """Individual approve/reject decision supporting quorum and duplicate prevention."""

    __tablename__ = "approval_decisions"
    __table_args__ = (
        UniqueConstraint("approval_id", "approver_id", name="uq_approval_decisions_approval_approver"),
        Index("ix_approval_decisions_tenant_approval", "tenant_id", "approval_id"),
    )

    decision_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    approval_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    approver_id: Mapped[str] = mapped_column(String(128), nullable=False)
    decision: Mapped[str] = mapped_column(String(16), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ApprovalAuditEventModel(Base, UUIDPrimaryKeyMixin):
    """Append-only audit trail for approval lifecycle, decisions, and execution."""

    __tablename__ = "approval_audit_events"
    __table_args__ = (
        Index("ix_approval_audit_tenant_approval", "tenant_id", "approval_id"),
    )

    event_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    approval_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    actor_id: Mapped[str] = mapped_column(String(128), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    action_digest: Mapped[str] = mapped_column(String(128), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ApprovalNotificationModel(Base, UUIDPrimaryKeyMixin):
    """Delivery state for notifications to eligible approvers."""

    __tablename__ = "approval_notifications"
    __table_args__ = (
        Index("ix_approval_notif_tenant_approval", "tenant_id", "approval_id"),
    )

    notification_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    approval_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    recipient_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    recipient_role: Mapped[str | None] = mapped_column(String(64), nullable=True)
    channel: Mapped[str] = mapped_column(String(32), default="in_app", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    delivered_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ApprovalExecutionLinkModel(Base, UUIDPrimaryKeyMixin):
    """Links approval IDs to workflow executions, tool calls, and reconciliation status."""

    __tablename__ = "approval_execution_links"
    __table_args__ = (
        UniqueConstraint("approval_id", name="uq_approval_execution_links_approval"),
        Index("ix_approval_exec_link_tenant_wf", "tenant_id", "workflow_execution_id"),
    )

    link_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    approval_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    workflow_execution_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    tool_call_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    execution_claim_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reconciliation_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    external_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
