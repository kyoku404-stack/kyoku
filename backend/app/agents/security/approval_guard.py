"""KEEP Phase 4.15 — Post-Approval Revalidation Guard (Phase 4.12 Integration)."""

from __future__ import annotations

from typing import Any

from backend.app.agents.approvals.contracts import ApprovalSecurityContext
from backend.app.agents.approvals.service import ApprovalService
from backend.app.agents.errors import AgentSecurityPolicyDeniedError
from backend.app.agents.security.audit import SecurityAuditService
from backend.app.agents.security.context import SecurityContext
from backend.app.agents.security.policy_engine import AgentPolicyEngine
from backend.app.agents.security.policy_models import PolicyDecision, PolicyRequest


class ApprovalRevalidationGuard:
    """Revalidates identity, policy, and canonical action_digest before executing approved actions."""

    def __init__(
        self,
        approval_service: ApprovalService,
        policy_engine: AgentPolicyEngine,
        audit_service: SecurityAuditService,
    ) -> None:
        self.approval_service = approval_service
        self.policy_engine = policy_engine
        self.audit_service = audit_service

    async def revalidate_and_claim(
        self,
        *,
        context: SecurityContext,
        approval_id: str,
        action_type: str,
        action_arguments: dict[str, Any],
        target_resource_ref: str | None = None,
        action_version: str | None = None,
    ) -> tuple[str, PolicyDecision]:
        # 1. Revalidate current policy for the action
        req = PolicyRequest(
            principal_id=context.principal_id,
            tenant_id=context.tenant_id,
            action=action_type,
            resource_type="action",
            resource_id=target_resource_ref,
            execution_id=context.execution_id,
            resource_tenant_id=context.tenant_id,
        )
        decision = self.policy_engine.evaluate(context, req)
        await self.audit_service.record_decision(
            context=context,
            request=req,
            decision=decision,
            details={"approval_id": approval_id, "stage": "post_approval_revalidation"},
        )
        if decision.effect == "deny":
            raise AgentSecurityPolicyDeniedError(
                decision.reason_code,
                f"Post-approval policy revalidation denied '{action_type}': {decision.reason_code}.",
            )

        # 2. Revalidate Phase 4.12 approval state, expiry, and canonical SHA-256 action_digest
        apr_ctx = ApprovalSecurityContext(
            tenant_id=context.tenant_id,
            user_id=context.principal_id,
            roles=list(context.roles),
            permissions=sorted(context.permissions),
        )
        _record, claim_id = await self.approval_service.revalidate_and_claim_execution(
            approval_id=approval_id,
            actor=apr_ctx,
            action_type=action_type,
            action_arguments=action_arguments,
            target_resource_ref=target_resource_ref,
            action_version=action_version,
        )
        return claim_id, decision
