"""KEEP Phase 4.14 — Agent Monitoring & Observability Operations FastAPI Endpoints.

Exposes:
- `GET /api/v1/observability/overview`
- `GET /api/v1/observability/executions/{execution_id}`
- `GET /api/v1/observability/executions/{execution_id}/events`
- `GET /api/v1/observability/traces/{trace_id}`
- `GET /api/v1/observability/agents/{agent_id}/metrics`
- `GET /api/v1/observability/dependencies`
- `GET /api/v1/observability/alerts`
- `GET /api/v1/observability/health`
"""

from __future__ import annotations

from typing import Any

from backend.app.agents.errors import AgentLayerError
from backend.app.agents.observability.alerts import AlertRecord
from backend.app.agents.observability.diagnostics import ExecutionDiagnosticsService
from backend.app.agents.observability.logging_config import StructuredLogEvent
from backend.app.agents.observability.repository import (
    ExecutionDiagnosticRecord,
    SqlAlchemyObservabilityRepository,
)
from backend.app.agents.observability.tracing import TraceRecord
from backend.app.api.dependencies.auth import AuthenticatedUser
from backend.app.api.dependencies.authorization import require_permission
from backend.app.core.exceptions import AppException
from backend.app.db.session import async_session_factory
from backend.app.schemas.envelope import ApiResponse
from backend.app.services.ai.interfaces import AIPermission
from fastapi import APIRouter, Depends, Request

router = APIRouter(tags=["Agent Observability"])


def _raise_http(exc: AgentLayerError) -> None:
    raise AppException(
        message=str(exc),
        code=exc.code.value,
        status_code=exc.http_status,
        details=exc.details,
    ) from exc


def get_or_init_diagnostics_service(request: Request) -> ExecutionDiagnosticsService:
    svc = getattr(request.app.state, "observability_diagnostics_service", None)
    if svc is None:
        repo = SqlAlchemyObservabilityRepository(async_session_factory)
        svc = ExecutionDiagnosticsService(repository=repo)
        request.app.state.observability_diagnostics_service = svc
    return svc


@router.get(
    "/observability/overview",
    response_model=ApiResponse[dict[str, Any]],
    summary="Return platform operational health, latency, error rate, and alerts summary",
)
async def get_observability_overview(
    request: Request,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    svc = get_or_init_diagnostics_service(request)
    data = await svc.get_overview(str(current_user.organization_id))
    return ApiResponse(success=True, data=data)


@router.get(
    "/observability/executions/{execution_id}",
    response_model=ApiResponse[ExecutionDiagnosticRecord],
    summary="Return execution status, timing, and trace correlation reference",
)
async def get_execution_diagnostics(
    request: Request,
    execution_id: str,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[ExecutionDiagnosticRecord]:
    svc = get_or_init_diagnostics_service(request)
    try:
        rec = await svc.get_execution_diagnostics(execution_id, str(current_user.organization_id))
        return ApiResponse(success=True, data=rec)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/observability/executions/{execution_id}/events",
    response_model=ApiResponse[list[StructuredLogEvent]],
    summary="Retrieve correlated redacted events for an execution",
)
async def get_execution_events(
    request: Request,
    execution_id: str,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[StructuredLogEvent]]:
    svc = get_or_init_diagnostics_service(request)
    try:
        events = await svc.get_execution_events(execution_id, str(current_user.organization_id))
        return ApiResponse(success=True, data=events)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/observability/traces/{trace_id}",
    response_model=ApiResponse[TraceRecord],
    summary="Retrieve distributed trace and child spans for caller's tenant",
)
async def get_trace(
    request: Request,
    trace_id: str,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[TraceRecord]:
    svc = get_or_init_diagnostics_service(request)
    try:
        trace = svc.get_trace(trace_id, str(current_user.organization_id))
        return ApiResponse(success=True, data=trace)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/observability/agents/{agent_id}/metrics",
    response_model=ApiResponse[dict[str, Any]],
    summary="Return performance metrics for a specific agent",
)
async def get_agent_metrics(
    request: Request,
    agent_id: str,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    svc = get_or_init_diagnostics_service(request)
    data = svc.get_agent_metrics(str(current_user.organization_id), agent_id)
    return ApiResponse(success=True, data=data)


@router.get(
    "/observability/dependencies",
    response_model=ApiResponse[dict[str, Any]],
    summary="Return dependency health and error summaries",
)
async def get_dependencies(
    request: Request,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    svc = get_or_init_diagnostics_service(request)
    return ApiResponse(success=True, data=svc.get_dependencies())


@router.get(
    "/observability/alerts",
    response_model=ApiResponse[list[AlertRecord]],
    summary="List operational alerts visible to the caller's tenant",
)
async def list_alerts(
    request: Request,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[AlertRecord]]:
    svc = get_or_init_diagnostics_service(request)
    alerts = svc.list_alerts(str(current_user.organization_id))
    return ApiResponse(success=True, data=alerts)


@router.get(
    "/observability/health",
    response_model=ApiResponse[dict[str, Any]],
    summary="Return application and telemetry subsystem health",
)
async def get_observability_health(
    request: Request,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    svc = get_or_init_diagnostics_service(request)
    return ApiResponse(success=True, data=svc.get_health())
