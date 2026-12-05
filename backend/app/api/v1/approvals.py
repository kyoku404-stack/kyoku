"""KEEP Phase 4.12 — Human-in-the-Loop (HITL) & Approval System FastAPI Endpoints.

Exposes:
- `GET  /api/v1/approvals`
- `POST /api/v1/approvals`
- `GET  /api/v1/approvals/metrics`
- `GET  /api/v1/approvals/{approval_id}`
- `POST /api/v1/approvals/{approval_id}/approve`
- `POST /api/v1/approvals/{approval_id}/reject`
- `POST /api/v1/approvals/{approval_id}/cancel`
- `GET  /api/v1/approvals/{approval_id}/history`
"""

from __future__ import annotations

from typing import Literal

from backend.app.agents.approvals.contracts import (
    ApprovalAuditEventRecord,
    ApprovalCancelInput,
    ApprovalDecisionInput,
    ApprovalMetrics,
    ApprovalRequestCreate,
    ApprovalRequestRecord,
    ApprovalSecurityContext,
)
from backend.app.agents.approvals.repository import SqlAlchemyApprovalRepository
from backend.app.agents.approvals.service import ApprovalService
from backend.app.agents.errors import AgentLayerError
from backend.app.api.dependencies.auth import AuthenticatedUser
from backend.app.api.dependencies.authorization import require_permission
from backend.app.core.exceptions import AppException
from backend.app.db.session import async_session_factory
from backend.app.schemas.envelope import ApiResponse
from backend.app.services.ai.interfaces import AIPermission
from fastapi import APIRouter, Depends, Query, Request, status

router = APIRouter(tags=["HITL Approvals"])


def _to_security_context(user: AuthenticatedUser) -> ApprovalSecurityContext:
    role_val = user.role.value if hasattr(user.role, "value") else str(user.role)
    perms = sorted(str(p.value if hasattr(p, "value") else p) for p in getattr(user, "permissions", ()))
    return ApprovalSecurityContext(
        tenant_id=str(user.organization_id),
        user_id=str(user.id),
        roles=[role_val],
        permissions=perms,
    )


def _raise_http(exc: AgentLayerError) -> None:
    raise AppException(
        message=str(exc),
        code=exc.code.value,
        status_code=exc.http_status,
        details=exc.details,
    ) from exc


def get_or_init_approval_service(request: Request) -> ApprovalService:
    svc = getattr(request.app.state, "approval_service", None)
    if svc is None:
        repo = SqlAlchemyApprovalRepository(async_session_factory)
        svc = ApprovalService(repository=repo)
        request.app.state.approval_service = svc
    return svc


@router.get(
    "/approvals",
    response_model=ApiResponse[list[ApprovalRequestRecord]],
    summary="List approval requests visible to the current user",
)
async def list_approvals(
    request: Request,
    status_filter: str | None = Query(default=None, alias="status"),
    risk_level: Literal["low", "medium", "high", "critical"] | None = Query(default=None),
    action_type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[ApprovalRequestRecord]]:
    svc = get_or_init_approval_service(request)
    ctx = _to_security_context(current_user)
    try:
        items = await svc.list_requests(
            ctx,
            status=status_filter,
            risk_level=risk_level,
            action_type=action_type,
            limit=limit,
            offset=offset,
        )
        return ApiResponse(success=True, data=items)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.post(
    "/approvals",
    response_model=ApiResponse[ApprovalRequestRecord],
    status_code=status.HTTP_201_CREATED,
    summary="Create a durable approval request",
)
async def create_approval(
    request: Request,
    payload: ApprovalRequestCreate,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_INVOKE)),
) -> ApiResponse[ApprovalRequestRecord]:
    svc = get_or_init_approval_service(request)
    ctx = _to_security_context(current_user)
    try:
        record, _created = await svc.create_request(payload, ctx)
        return ApiResponse(success=True, data=record)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/approvals/metrics",
    response_model=ApiResponse[ApprovalMetrics],
    summary="Retrieve approval inbox operational metrics",
)
async def get_approval_metrics(
    request: Request,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[ApprovalMetrics]:
    svc = get_or_init_approval_service(request)
    ctx = _to_security_context(current_user)
    try:
        metrics = await svc.get_metrics(ctx)
        return ApiResponse(success=True, data=metrics)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/approvals/{approval_id}",
    response_model=ApiResponse[ApprovalRequestRecord],
    summary="Retrieve permitted approval request details",
)
async def get_approval(
    request: Request,
    approval_id: str,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[ApprovalRequestRecord]:
    svc = get_or_init_approval_service(request)
    ctx = _to_security_context(current_user)
    try:
        record = await svc.get_request(approval_id, ctx)
        return ApiResponse(success=True, data=record)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.post(
    "/approvals/{approval_id}/approve",
    response_model=ApiResponse[ApprovalRequestRecord],
    summary="Record an approval decision",
)
async def approve_request(
    request: Request,
    approval_id: str,
    payload: ApprovalDecisionInput | None = None,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[ApprovalRequestRecord]:
    svc = get_or_init_approval_service(request)
    ctx = _to_security_context(current_user)
    decision_payload = ApprovalDecisionInput(
        decision="approve",
        comment=payload.comment if payload else None,
    )
    try:
        record = await svc.decide(approval_id, decision_payload, ctx)
        return ApiResponse(success=True, data=record)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.post(
    "/approvals/{approval_id}/reject",
    response_model=ApiResponse[ApprovalRequestRecord],
    summary="Record a rejection decision",
)
async def reject_request(
    request: Request,
    approval_id: str,
    payload: ApprovalDecisionInput | None = None,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[ApprovalRequestRecord]:
    svc = get_or_init_approval_service(request)
    ctx = _to_security_context(current_user)
    decision_payload = ApprovalDecisionInput(
        decision="reject",
        comment=payload.comment if payload else None,
    )
    try:
        record = await svc.decide(approval_id, decision_payload, ctx)
        return ApiResponse(success=True, data=record)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.post(
    "/approvals/{approval_id}/cancel",
    response_model=ApiResponse[ApprovalRequestRecord],
    summary="Cancel a pending or approved request when permitted",
)
async def cancel_request(
    request: Request,
    approval_id: str,
    payload: ApprovalCancelInput | None = None,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_INVOKE)),
) -> ApiResponse[ApprovalRequestRecord]:
    svc = get_or_init_approval_service(request)
    ctx = _to_security_context(current_user)
    reason = payload.reason if payload else "Cancelled by requester or administrator."
    try:
        record = await svc.cancel(approval_id, reason, ctx)
        return ApiResponse(success=True, data=record)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/approvals/{approval_id}/history",
    response_model=ApiResponse[list[ApprovalAuditEventRecord]],
    summary="Retrieve append-only audit history for an approval request",
)
async def get_approval_history(
    request: Request,
    approval_id: str,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[ApprovalAuditEventRecord]]:
    svc = get_or_init_approval_service(request)
    ctx = _to_security_context(current_user)
    try:
        history = await svc.list_history(approval_id, ctx)
        return ApiResponse(success=True, data=history)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover
