"""KEEP Phase 4.12 — Human-in-the-Loop (HITL) & Approval System Package."""

from backend.app.agents.approvals.action_digest import (
    canonicalize_action,
    compute_action_digest,
    redact_sensitive_payload,
    verify_action_digest,
)
from backend.app.agents.approvals.audit import build_audit_event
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
from backend.app.agents.approvals.expiry import is_expired, sweep_expired_approvals
from backend.app.agents.approvals.notifications import ApprovalNotificationDispatcher
from backend.app.agents.approvals.policy import (
    DEFAULT_ACTION_POLICIES,
    ApprovalPolicy,
    ApprovalPolicyEngine,
    evaluate_approval_policy,
)
from backend.app.agents.approvals.repository import (
    BaseApprovalRepository,
    InMemoryApprovalRepository,
    SqlAlchemyApprovalRepository,
)
from backend.app.agents.approvals.service import ApprovalService
from backend.app.agents.approvals.transitions import (
    ALLOWED_APPROVAL_TRANSITIONS,
    TERMINAL_APPROVAL_STATUSES,
    is_valid_transition,
    validate_transition,
)

__all__ = [
    "ALLOWED_APPROVAL_TRANSITIONS",
    "DEFAULT_ACTION_POLICIES",
    "TERMINAL_APPROVAL_STATUSES",
    "ApprovalAuditAction",
    "ApprovalAuditEventRecord",
    "ApprovalCancelInput",
    "ApprovalDecisionInput",
    "ApprovalDecisionRecord",
    "ApprovalExecutionLinkRecord",
    "ApprovalMetrics",
    "ApprovalNotificationDispatcher",
    "ApprovalNotificationRecord",
    "ApprovalPolicy",
    "ApprovalPolicyEngine",
    "ApprovalRequestCreate",
    "ApprovalRequestRecord",
    "ApprovalSecurityContext",
    "ApprovalService",
    "ApprovalStatus",
    "BaseApprovalRepository",
    "DecisionType",
    "InMemoryApprovalRepository",
    "NotificationStatus",
    "ReconciliationStatus",
    "RiskLevel",
    "SqlAlchemyApprovalRepository",
    "build_audit_event",
    "canonicalize_action",
    "compute_action_digest",
    "evaluate_approval_policy",
    "is_expired",
    "is_valid_transition",
    "redact_sensitive_payload",
    "sweep_expired_approvals",
    "validate_transition",
    "verify_action_digest",
]
