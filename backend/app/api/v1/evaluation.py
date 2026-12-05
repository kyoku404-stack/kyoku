"""KEEP Phase 4.13 — Agent Evaluation & Benchmarking FastAPI Endpoints.

Exposes:
- `POST /api/v1/evaluation/runs`
- `GET  /api/v1/evaluation/runs`
- `GET  /api/v1/evaluation/runs/{run_id}`
- `GET  /api/v1/evaluation/runs/{run_id}/cases`
- `GET  /api/v1/evaluation/runs/{run_id}/report`
- `GET  /api/v1/evaluation/datasets`
- `GET  /api/v1/evaluation/benchmarks`
- `POST /api/v1/evaluation/compare`
- `GET  /api/v1/evaluation/metrics`
"""

from __future__ import annotations

from typing import Any

from backend.app.agents.errors import AgentLayerError
from backend.app.agents.evaluation.benchmark_service import EvaluationBenchmarkService
from backend.app.agents.evaluation.contracts import (
    BenchmarkRunCreate,
    BenchmarkRunResult,
    CaseEvaluationResult,
    EvaluationDatasetSummary,
    EvaluationReportRecord,
    EvaluationSecurityContext,
    MetricDefinition,
    RunCompareRequest,
    RunComparisonResult,
)
from backend.app.agents.evaluation.repository import SqlAlchemyEvaluationRepository
from backend.app.api.dependencies.auth import AuthenticatedUser
from backend.app.api.dependencies.authorization import require_permission
from backend.app.core.exceptions import AppException
from backend.app.db.session import async_session_factory
from backend.app.schemas.envelope import ApiResponse
from backend.app.services.ai.interfaces import AIPermission
from fastapi import APIRouter, Depends, Query, Request, status

router = APIRouter(tags=["Agent Evaluation"])


def _to_security_context(user: AuthenticatedUser) -> EvaluationSecurityContext:
    role_val = user.role.value if hasattr(user.role, "value") else str(user.role)
    perms = sorted(str(p.value if hasattr(p, "value") else p) for p in getattr(user, "permissions", ()))
    return EvaluationSecurityContext(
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


def get_or_init_evaluation_service(request: Request) -> EvaluationBenchmarkService:
    svc = getattr(request.app.state, "evaluation_service", None)
    if svc is None:
        repo = SqlAlchemyEvaluationRepository(async_session_factory)
        svc = EvaluationBenchmarkService(repository=repo)
        request.app.state.evaluation_service = svc
    return svc


@router.post(
    "/evaluation/runs",
    response_model=ApiResponse[BenchmarkRunResult],
    status_code=status.HTTP_201_CREATED,
    summary="Start and execute an evaluation benchmark run",
)
async def start_evaluation_run(
    request: Request,
    payload: BenchmarkRunCreate,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_INVOKE)),
) -> ApiResponse[BenchmarkRunResult]:
    svc = get_or_init_evaluation_service(request)
    ctx = _to_security_context(current_user)
    try:
        run = await svc.start_run(payload, ctx)
        return ApiResponse(success=True, data=run)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/evaluation/runs",
    response_model=ApiResponse[list[BenchmarkRunResult]],
    summary="List evaluation benchmark runs in the caller's tenant",
)
async def list_evaluation_runs(
    request: Request,
    dataset_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[BenchmarkRunResult]]:
    svc = get_or_init_evaluation_service(request)
    ctx = _to_security_context(current_user)
    runs = await svc.list_runs(ctx, dataset_id=dataset_id, limit=limit)
    return ApiResponse(success=True, data=runs)


@router.get(
    "/evaluation/runs/{run_id}",
    response_model=ApiResponse[BenchmarkRunResult],
    summary="Retrieve benchmark run status and aggregate metrics",
)
async def get_evaluation_run(
    request: Request,
    run_id: str,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[BenchmarkRunResult]:
    svc = get_or_init_evaluation_service(request)
    ctx = _to_security_context(current_user)
    try:
        run = await svc.get_run(run_id, ctx)
        return ApiResponse(success=True, data=run)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/evaluation/runs/{run_id}/cases",
    response_model=ApiResponse[list[CaseEvaluationResult]],
    summary="Inspect per-case evaluation outcomes",
)
async def get_evaluation_run_cases(
    request: Request,
    run_id: str,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[CaseEvaluationResult]]:
    svc = get_or_init_evaluation_service(request)
    ctx = _to_security_context(current_user)
    try:
        cases = await svc.get_run_cases(run_id, ctx)
        return ApiResponse(success=True, data=cases)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/evaluation/runs/{run_id}/report",
    response_model=ApiResponse[EvaluationReportRecord],
    summary="Retrieve detailed evaluation report",
)
async def get_evaluation_run_report(
    request: Request,
    run_id: str,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[EvaluationReportRecord]:
    svc = get_or_init_evaluation_service(request)
    ctx = _to_security_context(current_user)
    try:
        report = await svc.get_run_report(run_id, ctx)
        return ApiResponse(success=True, data=report)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/evaluation/datasets",
    response_model=ApiResponse[list[EvaluationDatasetSummary]],
    summary="List accessible benchmark datasets and versions",
)
async def list_evaluation_datasets(
    request: Request,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[EvaluationDatasetSummary]]:
    svc = get_or_init_evaluation_service(request)
    return ApiResponse(success=True, data=svc.list_datasets())


@router.get(
    "/evaluation/benchmarks",
    response_model=ApiResponse[dict[str, Any]],
    summary="List registered benchmarks and baselines",
)
async def list_benchmarks(
    request: Request,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    svc = get_or_init_evaluation_service(request)
    ctx = _to_security_context(current_user)
    data = await svc.list_benchmarks(ctx)
    return ApiResponse(success=True, data=data)


@router.post(
    "/evaluation/compare",
    response_model=ApiResponse[RunComparisonResult],
    summary="Compare two completed benchmark runs",
)
async def compare_evaluation_runs(
    request: Request,
    payload: RunCompareRequest,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[RunComparisonResult]:
    svc = get_or_init_evaluation_service(request)
    ctx = _to_security_context(current_user)
    try:
        cmp_res = await svc.compare_runs(payload.baseline_run_id, payload.candidate_run_id, ctx)
        return ApiResponse(success=True, data=cmp_res)
    except AgentLayerError as exc:
        _raise_http(exc)
        raise  # pragma: no cover


@router.get(
    "/evaluation/metrics",
    response_model=ApiResponse[list[MetricDefinition]],
    summary="Retrieve supported evaluation metric definitions",
)
async def list_evaluation_metrics(
    request: Request,
    current_user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[MetricDefinition]]:
    svc = get_or_init_evaluation_service(request)
    return ApiResponse(success=True, data=svc.list_metrics())
