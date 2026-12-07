"""Authorization and Phase 4.12 approval policies for containment & recovery."""

from __future__ import annotations

from backend.app.agents.errors import (
    IncidentActionApprovalRequiredError,
    IncidentActionDeniedError,
)
from backend.app.agents.recovery.contracts import ResponseActionSpec
from backend.app.agents.security.context import SecurityContext
from backend.app.agents.security.policy_engine import AgentPolicyEngine
from backend.app.agents.security.policy_models import PolicyRequest
from backend.app.models.agent_approvals import ApprovalRequestModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def authorize_response_action(
    *,
    session: AsyncSession,
    security_context: SecurityContext,
    spec: ResponseActionSpec,
    target_id: str,
    high_impact: bool = False,
    approval_id: str | None = None,
    policy_engine: AgentPolicyEngine | None = None,
) -> None:
    """Enforce Phase 4.15 policy authorization and Phase 4.12 human approval for high-impact recovery."""
    if not security_context.issuer_verified:
        raise IncidentActionDeniedError("Unverified security context cannot execute incident actions.")

    has_manage = "agent.manage" in security_context.permissions or any(
        r.upper() in {"ORG_ADMIN", "ADMIN", "SUPER_ADMIN", "SECURITY_ADMIN"}
        for r in security_context.roles
    )
    if not has_manage:
        raise IncidentActionDeniedError(
            "Caller lacks 'agent.manage' permission for incident containment/recovery.",
            details={"principal_id": security_context.principal_id},
        )

    if policy_engine is not None:
        decision = policy_engine.evaluate(
            security_context,
            PolicyRequest(
                action=f"incident.{spec.action_type}",
                resource_type="incident_target",
                resource_id=target_id,
                tenant_id=security_context.tenant_id,
            ),
        )
        if not decision.allowed and decision.effect == "deny":
            raise IncidentActionDeniedError(
                f"Security policy denied '{spec.action_type}': {decision.reason_code}",
                details={"reason_code": decision.reason_code},
            )

    if spec.requires_approval_when_high_impact and high_impact:
        if not approval_id:
            raise IncidentActionApprovalRequiredError(spec.action_type)
        stmt = select(ApprovalRequestModel).where(
            ApprovalRequestModel.tenant_id == security_context.tenant_id,
            ApprovalRequestModel.approval_id == approval_id,
        )
        row = (await session.execute(stmt)).scalar_one_or_none()
        if row is not None and row.status != "approved":
            raise IncidentActionApprovalRequiredError(spec.action_type, approval_id=approval_id)
