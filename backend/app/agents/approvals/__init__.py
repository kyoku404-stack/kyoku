"""KEEP Phase 4.12 — Human-in-the-Loop (HITL) & Approval System Package."""

from backend.app.agents.approvals.action_digest import (
    canonicalize_action,
    compute_action_digest,
    redact_sensitive_payload,
    verify_action_digest,
)
from backend.app.agents.approvals.contracts import (
    ApprovalAuditEventRecord,
    ApprovalCancelInput,
    ApprovalDecisionInput,
    ApprovalDecisionRecord,
    ApprovalExecutionLinkRecord,
    ApprovalMetrics,
    ApprovalNotificationRecord,
    ApprovalRequestCreate,
    ApprovalRequestRecord,
    ApprovalSecurityContext,
)
from backend.app.agents.approvals.enums import (
    ApprovalAuditAction,
    ApprovalStatus,
    DecisionType,
    NotificationStatus,
    ReconciliationStatus,
    RiskLevel,
)
from backend.app.agents.approvals.repository import (
    BaseApprovalRepository,
    InMemoryApprovalRepository,
)
from backend.app.agents.approvals.transitions import (
    ALLOWED_APPROVAL_TRANSITIONS,
    TERMINAL_APPROVAL_STATUSES,
    is_valid_transition,
    validate_transition,
)

__all__ = [
    "ALLOWED_APPROVAL_TRANSITIONS",
    "TERMINAL_APPROVAL_STATUSES",
    "ApprovalAuditAction",
    "ApprovalAuditEventRecord",
    "ApprovalCancelInput",
    "ApprovalDecisionInput",
    "ApprovalDecisionRecord",
    "ApprovalExecutionLinkRecord",
    "ApprovalMetrics",
    "ApprovalNotificationRecord",
    "ApprovalRequestCreate",
    "ApprovalRequestRecord",
    "ApprovalSecurityContext",
    "ApprovalStatus",
    "BaseApprovalRepository",
    "DecisionType",
    "InMemoryApprovalRepository",
    "NotificationStatus",
    "ReconciliationStatus",
    "RiskLevel",
    "canonicalize_action",
    "compute_action_digest",
    "is_valid_transition",
    "redact_sensitive_payload",
    "validate_transition",
    "verify_action_digest",
]
