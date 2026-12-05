"""KEEP Phase 4.12 — Append-Only Approval Audit Helper."""

from __future__ import annotations

from typing import Any

from backend.app.agents.approvals.contracts import (
    ApprovalAuditEventRecord,
    new_audit_event_id,
    utc_now,
)


def build_audit_event(
    *,
    approval_id: str,
    tenant_id: str,
    action: str,
    actor_id: str,
    action_digest: str,
    from_status: str | None = None,
    to_status: str | None = None,
    reason: str | None = None,
    details: dict[str, Any] | None = None,
) -> ApprovalAuditEventRecord:
    """Builds a canonical append-only approval audit event."""
    return ApprovalAuditEventRecord(
        event_id=new_audit_event_id(),
        approval_id=approval_id,
        tenant_id=tenant_id,
        action=action,
        actor_id=actor_id,
        from_status=from_status,
        to_status=to_status,
        action_digest=action_digest,
        reason=reason,
        details=details or {},
        created_at=utc_now(),
    )
