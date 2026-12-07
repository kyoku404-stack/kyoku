"""KEEP Phase 4.15 — Append-Only Security Audit Service."""

from __future__ import annotations

from typing import Any

from backend.app.agents.security.context import SecurityContext
from backend.app.agents.security.policy_models import (
    PolicyDecision,
    PolicyRequest,
    SecurityAuditEventRecord,
)
from backend.app.agents.security.redaction import redact_security_details
from backend.app.agents.security.repository import BaseAgentSecurityRepository


class SecurityAuditService:
    """Persists redacted, append-only authorization & security audit events."""

    def __init__(self, repository: BaseAgentSecurityRepository) -> None:
        self.repository = repository

    async def record_decision(
        self,
        *,
        context: SecurityContext,
        request: PolicyRequest,
        decision: PolicyDecision,
        details: dict[str, Any] | None = None,
    ) -> SecurityAuditEventRecord:
        event = SecurityAuditEventRecord(
            tenant_id=context.tenant_id,
            principal_id=context.principal_id,
            agent_id=context.agent_id,
            execution_id=context.execution_id or request.execution_id,
            action=request.action,
            resource_type=request.resource_type,
            resource_id=request.resource_id,
            decision=decision.effect,
            policy_id=decision.policy_id,
            policy_version=decision.policy_version,
            reason_code=decision.reason_code,
            correlation_id=context.correlation_id,
            details=redact_security_details(details or {}),
        )
        return await self.repository.add_audit_event(event)
