"""KEEP Phase 4.17 — Agent Incident Management & Recovery FastAPI Endpoints."""

from __future__ import annotations

import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.errors import AgentLayerError
from backend.app.agents.incident_detection.contracts import IncidentSignal
from backend.app.agents.incidents.contracts import IncidentSeverity
from backend.app.agents.incidents.service import IncidentManagementService
from backend.app.agents.security.context import SecurityContext, build_verified_context
from backend.app.api.dependencies.auth import AuthenticatedUser
from backend.app.api.dependencies.authorization import require_permission
from backend.app.core.exceptions import AppException
from backend.app.db.session import async_session_factory
from backend.app.schemas.envelope import ApiResponse
from backend.app.services.ai.interfaces import AIPermission
from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/incidents", tags=["Agent Incident Management & Recovery"])


class SignalIngestRequest(BaseModel):
    signal_id: str | None = None
    source: str = Field(..., min_length=1, max_length=64)
    signal_type: str = Field(..., min_length=1, max_length=128)
    resource_type: str = Field(..., min_length=1, max_length=64)
    resource_id: str = Field(..., min_length=1, max_length=128)
    correlation_id: str | None = None
    occurred_at: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class IncidentCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    severity: IncidentSeverity = "medium"
    category: str = Field(default="operational", min_length=1, max_length=64)
    source_type: str = Field(default="manual", min_length=1, max_length=64)
    source_id: str = Field(default="manual", min_length=1, max_length=128)
    owner_id: str | None = None
    correlation_id: str | None = None


class AssignOwnerRequest(BaseModel):
    owner_id: str = Field(..., min_length=1, max_length=128)


class ContainmentRequest(BaseModel):
    action_type: str = Field(..., min_length=1, max_length=64)
    target_type: str = Field(..., min_length=1, max_length=64)
    target_id: str = Field(..., min_length=1, max_length=128)
    idempotency_key: str | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)


class RecoveryRequest(BaseModel):
    action_type: str = Field(..., min_length=1, max_length=64)
    target_type: str = Field(..., min_length=1, max_length=64)
    target_id: str = Field(..., min_length=1, max_length=128)
    idempotency_key: str | None = None
    high_impact: bool = False
    approval_id: str | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)


class ResolveIncidentRequest(BaseModel):
    evidence_summary: str = Field(..., min_length=1)
    checks: dict[str, Any] = Field(default_factory=dict)
    passed: bool = True


class CloseIncidentRequest(BaseModel):
    root_cause: str = Field(..., min_length=1)
    impact_summary: str = Field(..., min_length=1)
    corrective_actions: list[str] = Field(default_factory=list)
    lessons_learned: str = ""


def _to_security_context(user: AuthenticatedUser, request: Request) -> SecurityContext:
    role_val = user.role.value if hasattr(user.role, "value") else str(user.role)
    return build_verified_context(
        tenant_id=str(user.organization_id),
        principal_id=str(user.id),
        principal_type="user",
        roles=(role_val,),
        explicit_permissions=frozenset(
            {AIPermission.AGENT_VIEW.value, AIPermission.AGENT_MANAGE.value}
        ),
        correlation_id=request.headers.get("X-Request-ID"),
    )


def _raise_app_exc(exc: AgentLayerError) -> AppException:
    return AppException(
        message=str(exc),
        code=exc.code.value,
        status_code=exc.http_status,
        details=exc.details,
    )


@router.post(
    "/signals",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def ingest_incident_signal(
    payload: SignalIngestRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        signal = IncidentSignal(
            signal_id=payload.signal_id or f"sig_{uuid.uuid4().hex[:12]}",
            tenant_id=str(user.organization_id),
            source=payload.source,
            signal_type=payload.signal_type,
            resource_type=payload.resource_type,
            resource_id=payload.resource_id,
            correlation_id=payload.correlation_id,
            occurred_at=payload.occurred_at or datetime.now(UTC).isoformat(),
            details=payload.details,
        )
        async with async_session_factory() as session:
            service = IncidentManagementService(session)
            incident, deduplicated = await service.ingest_signal(
                signal=signal,
                actor_id=str(user.id),
                expected_tenant_id=str(user.organization_id),
            )
            await session.commit()
            return ApiResponse(
                success=True,
                data={"incident": asdict(incident), "deduplicated": deduplicated},
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("", response_model=ApiResponse[list[dict[str, Any]]])
async def list_incidents(
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[dict[str, Any]]]:
    async with async_session_factory() as session:
        service = IncidentManagementService(session)
        items = await service.list_incidents(
            tenant_id=str(user.organization_id),
            status=status_filter,
            severity=severity,
        )
        return ApiResponse(success=True, data=[asdict(i) for i in items])


@router.post(
    "",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def create_incident(
    payload: IncidentCreateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = IncidentManagementService(session)
            incident = await service.create_manual_incident(
                tenant_id=str(user.organization_id),
                title=payload.title,
                description=payload.description,
                severity=payload.severity,
                category=payload.category,
                source_type=payload.source_type,
                source_id=payload.source_id,
                actor_id=str(user.id),
                owner_id=payload.owner_id,
                correlation_id=payload.correlation_id,
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(incident))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/{incident_id}", response_model=ApiResponse[dict[str, Any]])
async def get_incident_details(
    incident_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = IncidentManagementService(session)
            details = await service.get_incident_details(
                tenant_id=str(user.organization_id), incident_id=incident_id
            )
            return ApiResponse(
                success=True,
                data={
                    "incident": asdict(details["incident"]),
                    "resource_links": [asdict(l) for l in details["resource_links"]],
                    "verifications": [asdict(v) for v in details["verifications"]],
                    "postmortem": (
                        asdict(details["postmortem"]) if details["postmortem"] else None
                    ),
                    "actions": [
                        {
                            "action": asdict(a["action"]),
                            "attempts": [asdict(att) for att in a["attempts"]],
                        }
                        for a in details["actions"]
                    ],
                    "recommended_recovery_actions": details["recommended_recovery_actions"],
                },
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/{incident_id}/timeline", response_model=ApiResponse[list[dict[str, Any]]])
async def get_incident_timeline(
    incident_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[dict[str, Any]]]:
    try:
        async with async_session_factory() as session:
            service = IncidentManagementService(session)
            events = await service.get_timeline(
                tenant_id=str(user.organization_id), incident_id=incident_id
            )
            return ApiResponse(success=True, data=[asdict(e) for e in events])
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/{incident_id}/assign", response_model=ApiResponse[dict[str, Any]])
async def assign_incident_owner(
    incident_id: str,
    payload: AssignOwnerRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = IncidentManagementService(session)
            incident = await service.assign_owner(
                tenant_id=str(user.organization_id),
                incident_id=incident_id,
                owner_id=payload.owner_id,
                actor_id=str(user.id),
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(incident))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/{incident_id}/contain", response_model=ApiResponse[dict[str, Any]])
async def contain_incident(
    incident_id: str,
    payload: ContainmentRequest,
    request: Request,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        sec_ctx = _to_security_context(user, request)
        async with async_session_factory() as session:
            service = IncidentManagementService(session)
            action, incident = await service.execute_containment(
                security_context=sec_ctx,
                incident_id=incident_id,
                action_type=payload.action_type,
                target_type=payload.target_type,
                target_id=payload.target_id,
                idempotency_key=payload.idempotency_key or f"idem_{uuid.uuid4().hex[:12]}",
                parameters=payload.parameters,
            )
            await session.commit()
            return ApiResponse(
                success=True,
                data={"action": asdict(action), "incident": asdict(incident)},
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/{incident_id}/recover", response_model=ApiResponse[dict[str, Any]])
async def recover_incident(
    incident_id: str,
    payload: RecoveryRequest,
    request: Request,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        sec_ctx = _to_security_context(user, request)
        async with async_session_factory() as session:
            service = IncidentManagementService(session)
            action, incident = await service.execute_recovery(
                security_context=sec_ctx,
                incident_id=incident_id,
                action_type=payload.action_type,
                target_type=payload.target_type,
                target_id=payload.target_id,
                idempotency_key=payload.idempotency_key or f"idem_{uuid.uuid4().hex[:12]}",
                high_impact=payload.high_impact,
                approval_id=payload.approval_id,
                parameters=payload.parameters,
            )
            await session.commit()
            return ApiResponse(
                success=True,
                data={"action": asdict(action), "incident": asdict(incident)},
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/{incident_id}/actions", response_model=ApiResponse[list[dict[str, Any]]])
async def list_incident_actions(
    incident_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[dict[str, Any]]]:
    try:
        async with async_session_factory() as session:
            service = IncidentManagementService(session)
            actions = await service.list_actions(
                tenant_id=str(user.organization_id), incident_id=incident_id
            )
            return ApiResponse(
                success=True,
                data=[
                    {
                        "action": asdict(item["action"]),
                        "attempts": [asdict(att) for att in item["attempts"]],
                    }
                    for item in actions
                ],
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/{incident_id}/resolve", response_model=ApiResponse[dict[str, Any]])
async def resolve_incident(
    incident_id: str,
    payload: ResolveIncidentRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = IncidentManagementService(session)
            incident, verification = await service.resolve_incident(
                tenant_id=str(user.organization_id),
                incident_id=incident_id,
                verified_by=str(user.id),
                evidence_summary=payload.evidence_summary,
                checks=payload.checks,
                passed=payload.passed,
            )
            await session.commit()
            return ApiResponse(
                success=True,
                data={"incident": asdict(incident), "verification": asdict(verification)},
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/{incident_id}/close", response_model=ApiResponse[dict[str, Any]])
async def close_incident(
    incident_id: str,
    payload: CloseIncidentRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = IncidentManagementService(session)
            incident, postmortem = await service.close_incident(
                tenant_id=str(user.organization_id),
                incident_id=incident_id,
                author_id=str(user.id),
                root_cause=payload.root_cause,
                impact_summary=payload.impact_summary,
                corrective_actions=payload.corrective_actions,
                lessons_learned=payload.lessons_learned,
            )
            await session.commit()
            return ApiResponse(
                success=True,
                data={"incident": asdict(incident), "postmortem": asdict(postmortem)},
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc
