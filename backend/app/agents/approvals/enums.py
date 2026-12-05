"""KEEP Phase 4.12 — Approval System Enumerations."""

from __future__ import annotations

from enum import Enum


class ApprovalStatus(str, Enum):
    """Explicit lifecycle states for a KEEP HITL approval request."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    EXECUTING = "executing"
    EXECUTED = "executed"
    FAILED = "failed"
    INVALIDATED = "invalidated"


class DecisionType(str, Enum):
    """Permitted human decision actions on a pending approval."""

    APPROVE = "approve"
    REJECT = "reject"


class RiskLevel(str, Enum):
    """Action risk classifications governing approval requirements."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalAuditAction(str, Enum):
    """Append-only audit trail action identifiers."""

    REQUEST_CREATED = "approval.created"
    DECISION_RECORDED = "approval.decision_recorded"
    APPROVED = "approval.approved"
    REJECTED = "approval.rejected"
    CANCELLED = "approval.cancelled"
    EXPIRED = "approval.expired"
    INVALIDATED = "approval.invalidated"
    EXECUTION_CLAIMED = "approval.execution_claimed"
    EXECUTION_SUCCEEDED = "approval.execution_succeeded"
    EXECUTION_FAILED = "approval.execution_failed"
    EXECUTION_RECONCILED = "approval.execution_reconciled"
    NOTIFICATION_QUEUED = "approval.notification_queued"


class NotificationStatus(str, Enum):
    """Delivery state for approval notifications."""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


class ReconciliationStatus(str, Enum):
    """Execution link reconciliation status for external side-effect safety."""

    PENDING = "pending"
    CLAIMED = "claimed"
    COMPLETED = "completed"
    UNCERTAIN = "uncertain"
    RECONCILED = "reconciled"
    ABORTED = "aborted"
