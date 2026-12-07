"""KEEP Phase 4.15 — Central Policy Enforcement Point (PEP)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any

from backend.app.agents.approvals.contracts import (
    ApprovalRequestCreate,
    ApprovalSecurityContext,
    utc_now,
)
from backend.app.agents.approvals.service import ApprovalService
from backend.app.agents.errors import (
    AgentSecurityPolicyDeniedError,
    ToolDisabledError,
    ToolNotFoundError,
)
from backend.app.agents.security.audit import SecurityAuditService
from backend.app.agents.security.context import SecurityContext
from backend.app.agents.security.policy_engine import AgentPolicyEngine
from backend.app.agents.security.policy_models import PolicyDecision, PolicyRequest
from backend.app.agents.security.threat_detection import DeterministicThreatDetector
from backend.app.agents.tools.contracts import (
    ToolCallRequest,
    ToolCallResult,
    ToolContext,
)
from backend.app.agents.tools.registry import ToolRegistry


class PolicyEnforcementPoint:
    """Central PEP enforcing policies, threat controls, approvals, and audit logging."""

    def __init__(
        self,
        *,
        policy_engine: AgentPolicyEngine,
        audit_service: SecurityAuditService,
        threat_detector: DeterministicThreatDetector,
        approval_service: ApprovalService | None = None,
    ) -> None:
        self.policy_engine = policy_engine
        self.audit_service = audit_service
        self.threat_detector = threat_detector
        self.approval_service = approval_service

    async def authorize_and_audit(
        self,
        *,
        context: SecurityContext,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        resource_tenant_id: str | None = None,
        attributes: dict[str, Any] | None = None,
        payload_to_screen: Any = None,
    ) -> PolicyDecision:
        if payload_to_screen is not None:
            await self.threat_detector.inspect_payload_or_raise(
                context=context,
                payload=payload_to_screen,
                source=f"{resource_type}:{action}",
            )

        req = PolicyRequest(
            principal_id=context.principal_id,
            tenant_id=context.tenant_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            execution_id=context.execution_id,
            resource_tenant_id=resource_tenant_id or context.tenant_id,
            attributes=attributes,
        )
        decision = self.policy_engine.evaluate(context, req)
        await self.audit_service.record_decision(
            context=context,
            request=req,
            decision=decision,
        )
        if decision.effect == "deny":
            await self.threat_detector.record_denial_and_check_anomaly(
                context=context,
                reason_code=decision.reason_code,
                action=action,
            )
            raise AgentSecurityPolicyDeniedError(
                decision.reason_code,
                f"Action '{action}' denied by KEEP security policy ({decision.reason_code}).",
            )
        return decision


async def execute_authorized_tool(
    *,
    context: SecurityContext,
    tool_request: ToolCallRequest,
    pep: PolicyEnforcementPoint,
    tool_registry: ToolRegistry,
    action_fn: Callable[[dict[str, Any], ToolContext], Awaitable[dict[str, Any]]] | None = None,
) -> ToolCallResult:
    """Authorizes a tool call via the Central PEP before execution (pauses on require_approval)."""
    try:
        tool = tool_registry.get(tool_request.tool_id)
    except (ToolNotFoundError, ToolDisabledError):
        tool = None
    if tool is None or not tool.metadata.enabled:
        await pep.threat_detector.record_denial_and_check_anomaly(
            context=context,
            reason_code="UNKNOWN_OR_DISABLED_TOOL",
            action=f"tool.execute:{tool_request.tool_id}",
        )
        return ToolCallResult.denied(
            call_id=tool_request.call_id,
            tool_id=tool_request.tool_id,
            reason=f"Tool '{tool_request.tool_id}' is unavailable or disabled.",
            error_code="UNKNOWN_OR_DISABLED_TOOL",
        )

    decision = await pep.authorize_and_audit(
        context=context,
        action=f"tool.execute:{tool_request.tool_id}",
        resource_type="tool",
        resource_id=tool_request.tool_id,
        payload_to_screen=tool_request.arguments,
    )

    if decision.effect == "require_approval":
        approval_id: str | None = None
        if pep.approval_service is not None:
            apr_ctx = ApprovalSecurityContext(
                tenant_id=context.tenant_id,
                user_id=context.principal_id,
                roles=list(context.roles),
                permissions=sorted(context.permissions),
            )
            created, _ = await pep.approval_service.create_request(
                ApprovalRequestCreate(
                    workflow_execution_id=getattr(tool_request, "workflow_execution_id", None) or context.execution_id,
                    tool_call_id=tool_request.call_id,
                    action_type=tool_request.tool_id,
                    action_summary=f"Execute protected tool '{tool_request.tool_id}'",
                    action_arguments=dict(tool_request.arguments),
                    reason=f"Policy '{decision.policy_id}' requires human approval.",
                    risk_level="high",
                    expires_at=utc_now() + timedelta(minutes=30),
                    idempotency_key=tool_request.idempotency_key
                    or f"sec_apr:{context.tenant_id}:{tool_request.call_id}",
                ),
                apr_ctx,
            )
            approval_id = created.approval_id
        return ToolCallResult.approval_required(
            call_id=tool_request.call_id,
            tool_id=tool_request.tool_id,
            reason="Human approval required before executing protected tool.",
            metadata={"approval_id": approval_id, "policy_id": decision.policy_id},
        )

    tool_ctx = ToolContext(
        tenant_id=context.tenant_id,
        user_id=context.principal_id,
        roles=list(context.roles),
        workflow_execution_id=getattr(tool_request, "workflow_execution_id", None) or context.execution_id,
    )
    if action_fn is not None:
        out = await action_fn(dict(tool_request.arguments), tool_ctx)
    else:
        out = await tool.execute(dict(tool_request.arguments), tool_ctx)
    return ToolCallResult.success(
        call_id=tool_request.call_id,
        tool_id=tool_request.tool_id,
        output=out,
    )
