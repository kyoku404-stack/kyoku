"""KEEP Phase 4.15 — Resource-Level & Classification Access Guard."""

from __future__ import annotations

from typing import Any

from backend.app.agents.errors import AgentSecurityPolicyDeniedError
from backend.app.agents.security.audit import SecurityAuditService
from backend.app.agents.security.context import SecurityContext
from backend.app.agents.security.policy_engine import AgentPolicyEngine
from backend.app.agents.security.policy_models import PolicyDecision, PolicyRequest


class ResourceAccessGuard:
    """Enforces resource-level & ABAC access before retrieval or knowledge operations."""

    def __init__(
        self,
        policy_engine: AgentPolicyEngine,
        audit_service: SecurityAuditService,
    ) -> None:
        self.policy_engine = policy_engine
        self.audit_service = audit_service

    async def authorize_resource(
        self,
        *,
        context: SecurityContext,
        action: str,
        resource_type: str,
        resource_id: str,
        resource_tenant_id: str,
        attributes: dict[str, Any] | None = None,
    ) -> PolicyDecision:
        req = PolicyRequest(
            principal_id=context.principal_id,
            tenant_id=context.tenant_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            execution_id=context.execution_id,
            resource_tenant_id=resource_tenant_id,
            attributes=attributes,
        )
        decision = self.policy_engine.evaluate(context, req)
        await self.audit_service.record_decision(
            context=context,
            request=req,
            decision=decision,
            details={"resource_tenant_id": resource_tenant_id},
        )
        if decision.effect == "deny":
            raise AgentSecurityPolicyDeniedError(
                decision.reason_code,
                f"Access denied to {resource_type} '{resource_id}': {decision.reason_code}.",
            )
        return decision
