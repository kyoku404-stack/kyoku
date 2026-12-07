"""KEEP Phase 4.15 — Agent Security, Permissions & Governance FastAPI Endpoints.

Exposes:
- `GET  /api/v1/security/me`
- `GET  /api/v1/security/agents/{agent_id}/permissions`
- `PUT  /api/v1/security/agents/{agent_id}/permissions`
- `GET  /api/v1/security/policies`
- `POST /api/v1/security/policies`
- `PUT  /api/v1/security/policies/{policy_id}`
- `POST /api/v1/security/check`
- `GET  /api/v1/security/audit-events`
- `GET  /api/v1/security/alerts`
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from backend.app.agents.errors import AgentLayerError
from backend.app.agents.security.audit import SecurityAuditService
from backend.app.agents.security.context import SecurityContext, build_verified_context
from backend.app.agents.security.policy_engine import AgentPolicyEngine
from backend.app.agents.security.policy_models import (
    AgentPermissionGrantUpdate,
    PolicyRequest,
    PolicySimulationRequest,
    SecurityAlertRecord,
    SecurityAuditEventRecord,
    SecurityPolicyCreate,
    SecurityPolicyRecord,
    SecurityPolicyUpdate,
)
from backend.app.agents.security.policy_registry import PolicyRegistry
from backend.app.agents.security.repository import SqlAlchemyAgentSecurityRepository
from backend.app.agents.security.roles import DEFAULT_AGENT_ROLE_PERMISSIONS
from backend.app.agents.security.threat_detection import DeterministicThreatDetector
from backend.app.api.dependencies.auth import AuthenticatedUser
from backend.app.api.dependencies.authorization import require_permission
from backend.app.core.exceptions import AppException
from backend.app.db.session import async_session_factory
from backend.app.schemas.envelope import ApiResponse
from backend.app.services.ai.interfaces import AIPermission
from fastapi import APIRouter, Depends, Query, Request, status

router = APIRouter(prefix="/security", tags=["Agent Security & Governance"])


def _to_security_context(user: AuthenticatedUser, request: Request) -> SecurityContext:
    role_val = user.role.value if hasattr(user.role, "value") else str(user.role)
    corr_id = request.headers.get("X-Request-ID")
    return build_verified_context(
        tenant_id=str(user.organization_id),
        principal_id=str(user.id),
        principal_type="user",
        roles=[role_val],
        correlation_id=corr_id,
    )


def _raise_http(exc: AgentLayerError) -> None:
    raise AppException(
        message=str(exc),
        code=exc.code.value,
        status_code=exc.http_status,
        details=exc.details,
    ) from exc


class AgentSecurityRuntime:
    """Shared server-side runtime bundle for Phase 4.15 API & enforcement."""

    def __init__(self) -> None:
        self.repository = SqlAlchemyAgentSecurityRepository(async_session_factory)
        self.registry = PolicyRegistry()
        self.policy_engine = AgentPolicyEngine(self.registry)
        self.audit_service = SecurityAuditService(self.repository)
        self.threat_detector = DeterministicThreatDetector(self.repository)


def get_agent_security_runtime(request: Request) -> AgentSecurityRuntime:
    rt = getattr(request.app.state, "agent_security_runtime", None)
    if rt is None:
        rt = AgentSecurityRuntime()
        request.app.state.agent_security_runtime = rt
    return rt


@router.get(
    "/me",
    response_model=ApiResponse[dict[str, Any]],
    summary="Inspect caller's verified identity and effective permissions",
)
async def get_security_me(
    request: Request,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    ctx = _to_security_context(current_user, request)
    return ApiResponse(
        success=True,
        data={
            "tenant_id": ctx.tenant_id,
            "principal_id": ctx.principal_id,
            "principal_type": ctx.principal_type,
            "roles": list(ctx.roles),
            "permissions": sorted(ctx.permissions),
            "correlation_id": ctx.correlation_id,
            "issuer_verified": ctx.issuer_verified,
        },
    )


@router.get(
    "/agents/{agent_id}/permissions",
    response_model=ApiResponse[dict[str, Any]],
    summary="Inspect an agent's effective permissions within the tenant",
)
async def get_agent_permissions(
    request: Request,
    agent_id: str,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    rt = get_agent_security_runtime(request)
    tenant_id = str(current_user.organization_id)
    explicit = await rt.repository.get_agent_permissions(tenant_id, agent_id)
    if explicit is not None:
        perms = sorted(explicit)
        source = "tenant_assignment"
    else:
        role_key = agent_id.replace("-", "_").lower()
        perms = sorted(DEFAULT_AGENT_ROLE_PERMISSIONS.get(role_key, frozenset()))
        source = "default_role"
    return ApiResponse(
        success=True,
        data={
            "tenant_id": tenant_id,
            "agent_id": agent_id,
            "permissions": perms,
            "source": source,
        },
    )


@router.put(
    "/agents/{agent_id}/permissions",
    response_model=ApiResponse[dict[str, Any]],
    summary="Update agent permission grants for the caller's tenant",
)
async def update_agent_permissions(
    request: Request,
    agent_id: str,
    payload: AgentPermissionGrantUpdate,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    rt = get_agent_security_runtime(request)
    tenant_id = str(current_user.organization_id)
    grant = await rt.repository.set_agent_permissions(
        tenant_id,
        agent_id,
        payload.permissions,
        resource_scope=payload.resource_scope,
    )
    rt.registry.set_agent_grants(tenant_id, agent_id, frozenset(payload.permissions))
    return ApiResponse(
        success=True,
        data={
            "assignment_id": grant.assignment_id,
            "tenant_id": tenant_id,
            "agent_id": agent_id,
            "permissions": grant.explicit_permissions,
            "resource_scope": grant.resource_scope,
        },
    )


@router.get(
    "/policies",
    response_model=ApiResponse[list[SecurityPolicyRecord]],
    summary="List tenant-scoped security policies",
)
async def list_security_policies(
    request: Request,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[list[SecurityPolicyRecord]]:
    rt = get_agent_security_runtime(request)
    policies = await rt.repository.list_policies(str(current_user.organization_id))
    return ApiResponse(success=True, data=policies)


@router.post(
    "/policies",
    response_model=ApiResponse[SecurityPolicyRecord],
    status_code=status.HTTP_201_CREATED,
    summary="Create a versioned security policy",
)
async def create_security_policy(
    request: Request,
    payload: SecurityPolicyCreate,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[SecurityPolicyRecord]:
    rt = get_agent_security_runtime(request)
    tenant_id = str(current_user.organization_id)
    rec = await rt.repository.create_policy(tenant_id, payload, str(current_user.id))
    all_policies = await rt.repository.list_policies(tenant_id)
    rt.registry.set_policies(tenant_id, all_policies)
    return ApiResponse(success=True, data=rec)


@router.put(
    "/policies/{policy_id}",
    response_model=ApiResponse[SecurityPolicyRecord],
    summary="Update a security policy and increment version",
)
async def update_security_policy(
    request: Request,
    policy_id: str,
    payload: SecurityPolicyUpdate,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[SecurityPolicyRecord]:
    rt = get_agent_security_runtime(request)
    tenant_id = str(current_user.organization_id)
    try:
        rec = await rt.repository.update_policy(tenant_id, policy_id, payload, str(current_user.id))
        all_policies = await rt.repository.list_policies(tenant_id)
        rt.registry.set_policies(tenant_id, all_policies)
        return ApiResponse(success=True, data=rec)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.post(
    "/check",
    response_model=ApiResponse[dict[str, Any]],
    summary="Run an authorized diagnostic policy simulation",
)
async def simulate_policy_check(
    request: Request,
    payload: PolicySimulationRequest,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    rt = get_agent_security_runtime(request)
    ctx = _to_security_context(current_user, request)
    policies = await rt.repository.list_policies(ctx.tenant_id)
    rt.registry.set_policies(ctx.tenant_id, policies)
    policy_req = PolicyRequest(
        principal_id=ctx.principal_id,
        tenant_id=ctx.tenant_id,
        action=payload.action,
        resource_type=payload.resource_type,
        resource_id=payload.resource_id,
        execution_id=ctx.execution_id,
        resource_tenant_id=payload.resource_tenant_id or ctx.tenant_id,
        attributes=payload.attributes,
    )
    decision = rt.policy_engine.evaluate(ctx, policy_req)
    await rt.audit_service.record_decision(
        context=ctx,
        request=policy_req,
        decision=decision,
        details={"mode": "diagnostic_simulation"},
    )
    return ApiResponse(success=True, data=asdict(decision))


@router.get(
    "/audit-events",
    response_model=ApiResponse[list[SecurityAuditEventRecord]],
    summary="Search permitted security audit events",
)
async def list_security_audit_events(
    request: Request,
    principal_id: str | None = Query(default=None),
    decision: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[list[SecurityAuditEventRecord]]:
    rt = get_agent_security_runtime(request)
    events = await rt.repository.list_audit_events(
        str(current_user.organization_id),
        principal_id=principal_id,
        decision=decision,
        limit=limit,
    )
    return ApiResponse(success=True, data=events)


@router.get(
    "/alerts",
    response_model=ApiResponse[list[SecurityAlertRecord]],
    summary="Inspect detected agent security alerts",
)
async def list_security_alerts(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[list[SecurityAlertRecord]]:
    rt = get_agent_security_runtime(request)
    alerts = await rt.repository.list_alerts(str(current_user.organization_id), limit=limit)
    return ApiResponse(success=True, data=alerts)
