"""KEEP Phase 4.12 — Core Approval Contracts & Security Context."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


def utc_now() -> datetime:
    """Returns timezone-aware UTC timestamp."""
    return datetime.now(UTC)


def new_approval_id() -> str:
    return f"apr_{uuid.uuid4().hex[:16]}"


def new_decision_id() -> str:
    return f"apd_{uuid.uuid4().hex[:16]}"


def new_audit_event_id() -> str:
    return f"apa_{uuid.uuid4().hex[:16]}"


def new_notification_id() -> str:
    return f"apn_{uuid.uuid4().hex[:16]}"


def new_link_id() -> str:
    return f"apl_{uuid.uuid4().hex[:16]}"


def new_claim_id() -> str:
    return f"apc_{uuid.uuid4().hex[:16]}"


ApprovalStatusLiteral = Literal[
    "pending",
    "approved",
    "rejected",
    "expired",
    "cancelled",
    "executing",
    "executed",
    "failed",
    "invalidated",
]

DecisionLiteral = Literal["approve", "reject"]
RiskLevelLiteral = Literal["low", "medium", "high", "critical"]


class ApprovalSecurityContext(BaseModel):
    """Trusted server-side security context derived from KEEP authentication."""

    tenant_id: str = Field(..., min_length=1)
    user_id: str = Field(..., min_length=1)
    roles: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)

    @property
    def normalized_roles(self) -> set[str]:
        return {r.strip().lower() for r in self.roles if r and r.strip()}

    @property
    def is_admin(self) -> bool:
        return bool(self.normalized_roles & {"admin", "org_admin", "orgadmin", "super_admin"})

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions or self.is_admin


class ApprovalRequestCreate(BaseModel):
    """Input schema for creating a durable approval request."""

    workflow_execution_id: str | None = None
    tool_call_id: str | None = None
    action_type: str = Field(..., min_length=1, max_length=128)
    action_summary: str = Field(..., min_length=1, max_length=2000)
    action_arguments: dict[str, Any] = Field(default_factory=dict)
    evidence_refs: list[str] = Field(default_factory=list)
    reason: str = Field(..., min_length=1, max_length=2000)
    risk_level: RiskLevelLiteral = "medium"
    expires_at: datetime
    idempotency_key: str = Field(..., min_length=1, max_length=255)
    required_approvals: int = Field(default=1, ge=1, le=10)
    allowed_approver_roles: list[str] = Field(default_factory=lambda: ["org_admin", "admin", "project_manager"])
    target_resource_ref: str | None = Field(default=None, max_length=255)
    action_version: str | None = Field(default=None, max_length=64)
    sensitive_fields: list[str] = Field(default_factory=list)

    @field_validator("expires_at")
    @classmethod
    def ensure_tz_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


class ApprovalDecisionInput(BaseModel):
    """Client payload for recording an approve/reject decision."""

    decision: DecisionLiteral
    comment: str | None = Field(default=None, max_length=2000)


class ApprovalCancelInput(BaseModel):
    """Client payload for cancelling an approval request."""

    reason: str = Field(default="Cancelled by requester or administrator.", min_length=1, max_length=1000)


class ApprovalDecisionRecord(BaseModel):
    """Persisted human decision record."""

    decision_id: str
    approval_id: str
    tenant_id: str
    approver_id: str
    decision: DecisionLiteral
    comment: str | None = None
    decided_at: datetime


class ApprovalRequestRecord(BaseModel):
    """Authoritative persisted approval request state."""

    approval_id: str
    tenant_id: str
    requester_id: str
    workflow_execution_id: str | None = None
    tool_call_id: str | None = None
    action_type: str
    action_summary: str
    action_arguments: dict[str, Any] = Field(default_factory=dict)
    action_digest: str
    policy_version: str
    status: ApprovalStatusLiteral = "pending"
    risk_level: RiskLevelLiteral = "medium"
    required_approvals: int = 1
    approval_count: int = 0
    rejection_count: int = 0
    allowed_approver_roles: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    reason: str
    target_resource_ref: str | None = None
    action_version: str | None = None
    idempotency_key: str
    version: int = 1
    execution_claim_id: str | None = None
    execution_outcome: dict[str, Any] | None = None
    created_at: datetime
    expires_at: datetime
    decided_at: datetime | None = None
    executed_at: datetime | None = None
    decisions: list[ApprovalDecisionRecord] = Field(default_factory=list)


class ApprovalAuditEventRecord(BaseModel):
    """Append-only audit trail entry."""

    event_id: str
    approval_id: str
    tenant_id: str
    action: str
    actor_id: str
    from_status: str | None = None
    to_status: str | None = None
    action_digest: str
    reason: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ApprovalNotificationRecord(BaseModel):
    """Persisted notification delivery record for eligible approvers."""

    notification_id: str
    approval_id: str
    tenant_id: str
    recipient_id: str | None = None
    recipient_role: str | None = None
    channel: str = "in_app"
    status: Literal["pending", "sent", "failed"] = "pending"
    delivered_at: datetime | None = None
    created_at: datetime


class ApprovalExecutionLinkRecord(BaseModel):
    """Links an approval request to a workflow/tool execution and tracks reconciliation."""

    link_id: str
    approval_id: str
    tenant_id: str
    workflow_execution_id: str | None = None
    tool_call_id: str | None = None
    execution_claim_id: str | None = None
    reconciliation_status: Literal[
        "pending", "claimed", "completed", "uncertain", "reconciled", "aborted"
    ] = "pending"
    external_ref: str | None = None
    created_at: datetime
    updated_at: datetime


class ApprovalMetrics(BaseModel):
    """Operational telemetry & latency metrics for the approval inbox."""

    tenant_id: str
    total_requests: int = 0
    pending_count: int = 0
    approved_count: int = 0
    rejected_count: int = 0
    expired_count: int = 0
    cancelled_count: int = 0
    executing_count: int = 0
    executed_count: int = 0
    failed_count: int = 0
    invalidated_count: int = 0
    avg_decision_latency_seconds: float = 0.0
    oldest_pending_age_seconds: float = 0.0
