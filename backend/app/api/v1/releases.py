"""KEEP Phase 4.18 — Agent Deployment, Versioning & Release Management FastAPI Endpoints."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from backend.app.agents.deployments.models import DeploymentStrategy
from backend.app.agents.deployments.service import DeploymentService
from backend.app.agents.errors import AgentLayerError
from backend.app.api.dependencies.auth import AuthenticatedUser
from backend.app.api.dependencies.authorization import require_permission
from backend.app.core.exceptions import AppException
from backend.app.db.session import async_session_factory
from backend.app.schemas.envelope import ApiResponse
from backend.app.services.ai.interfaces import AIPermission
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field

router = APIRouter(tags=["Agent Deployment, Versioning & Releases"])


class ReleaseCreateRequest(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=128)
    version: str = Field(..., min_length=1, max_length=64)
    prompt_text: str = Field(..., min_length=1)
    config: dict[str, Any] = Field(default_factory=dict)
    tool_versions: list[str] = Field(default_factory=list)
    workflow_version: str | None = None
    model_provider: str = "openai"
    model_name: str = "gpt-4o"
    required_permissions: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReleaseValidateRequest(BaseModel):
    evaluation_run_id: str | None = None
    unit_tests_passed: bool = True
    evaluation_score: float = Field(default=0.92, ge=0.0, le=1.0)
    evaluation_passed: bool = True
    security_passed: bool = True
    governance_passed: bool = True


class DeploymentCreateRequest(BaseModel):
    target_id: str = Field(..., min_length=1, max_length=128)
    environment: str = Field(..., pattern="^(development|staging|production)$")
    release_id: str = Field(..., min_length=1, max_length=128)
    strategy: DeploymentStrategy = "canary"
    previous_release_id: str | None = None
    approval_id: str | None = None


class DeploymentMutateRequest(BaseModel):
    expected_revision: int | None = None
    approval_id: str | None = None


class DeploymentHealthRequest(BaseModel):
    error_rate: float = Field(..., ge=0.0, le=1.0)
    citation_accuracy: float = Field(..., ge=0.0, le=1.0)
    p95_latency_ms: float = Field(..., ge=0.0)
    sample_size: int = Field(..., ge=1)
    incident_id: str | None = None
    auto_pause_on_regression: bool = True


class ExecutionPinRequest(BaseModel):
    execution_key: str = Field(..., min_length=1, max_length=128)


def _raise_app_exc(exc: AgentLayerError) -> AppException:
    return AppException(
        message=str(exc),
        code=exc.code.value,
        status_code=exc.http_status,
        details=exc.details,
    )


@router.post(
    "/releases",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def register_release(
    payload: ReleaseCreateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            manifest = await service.register_release(
                tenant_id=str(user.organization_id),
                agent_id=payload.agent_id,
                version=payload.version,
                prompt_text=payload.prompt_text,
                config=payload.config,
                tool_versions=payload.tool_versions,
                workflow_version=payload.workflow_version,
                created_by=str(user.id),
                model_provider=payload.model_provider,
                model_name=payload.model_name,
                required_permissions=payload.required_permissions,
                metadata=payload.metadata,
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(manifest))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/releases", response_model=ApiResponse[list[dict[str, Any]]])
async def list_releases(
    agent_id: str | None = Query(default=None),
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[dict[str, Any]]]:
    async with async_session_factory() as session:
        service = DeploymentService(session)
        releases = await service.list_releases(
            tenant_id=str(user.organization_id), agent_id=agent_id
        )
        return ApiResponse(success=True, data=[asdict(r) for r in releases])


@router.get("/agents/{agent_id}/releases", response_model=ApiResponse[list[dict[str, Any]]])
async def list_agent_releases(
    agent_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[dict[str, Any]]]:
    async with async_session_factory() as session:
        service = DeploymentService(session)
        releases = await service.list_releases(
            tenant_id=str(user.organization_id), agent_id=agent_id
        )
        return ApiResponse(success=True, data=[asdict(r) for r in releases])


@router.get("/releases/{release_id}", response_model=ApiResponse[dict[str, Any]])
async def get_release(
    release_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            manifest = await service.get_release(
                tenant_id=str(user.organization_id), release_id=release_id
            )
            return ApiResponse(success=True, data=asdict(manifest))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/releases/{release_id}/validate", response_model=ApiResponse[dict[str, Any]])
async def validate_release(
    release_id: str,
    payload: ReleaseValidateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            res = await service.validate_release(
                tenant_id=str(user.organization_id),
                release_id=release_id,
                actor_id=str(user.id),
                evaluation_run_id=payload.evaluation_run_id,
                unit_tests_passed=payload.unit_tests_passed,
                evaluation_score=payload.evaluation_score,
                evaluation_passed=payload.evaluation_passed,
                security_passed=payload.security_passed,
                governance_passed=payload.governance_passed,
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(res))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/releases/{release_id}/validation", response_model=ApiResponse[dict[str, Any] | None])
async def get_release_validation(
    release_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any] | None]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            res = await service.get_validation(
                tenant_id=str(user.organization_id), release_id=release_id
            )
            return ApiResponse(success=True, data=asdict(res) if res else None)
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/deployments", response_model=ApiResponse[list[dict[str, Any]]])
async def list_deployments(
    environment: str | None = Query(default=None),
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[dict[str, Any]]]:
    async with async_session_factory() as session:
        service = DeploymentService(session)
        deps = await service.list_deployments(
            tenant_id=str(user.organization_id), environment=environment
        )
        return ApiResponse(success=True, data=[asdict(d) for d in deps])


@router.post(
    "/deployments",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def create_deployment(
    payload: DeploymentCreateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            dep = await service.create_deployment(
                tenant_id=str(user.organization_id),
                target_id=payload.target_id,
                environment=payload.environment,
                release_id=payload.release_id,
                strategy=payload.strategy,
                previous_release_id=payload.previous_release_id,
                approval_id=payload.approval_id,
                actor_id=str(user.id),
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(dep))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/deployments/{deployment_id}", response_model=ApiResponse[dict[str, Any]])
async def get_deployment(
    deployment_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            dep = await service.get_deployment(
                tenant_id=str(user.organization_id), deployment_id=deployment_id
            )
            return ApiResponse(success=True, data=asdict(dep))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/deployments/{deployment_id}/promote", response_model=ApiResponse[dict[str, Any]])
async def promote_deployment(
    deployment_id: str,
    payload: DeploymentMutateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            dep = await service.promote_deployment(
                tenant_id=str(user.organization_id),
                deployment_id=deployment_id,
                actor_id=str(user.id),
                expected_revision=payload.expected_revision,
                approval_id=payload.approval_id,
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(dep))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/deployments/{deployment_id}/pause", response_model=ApiResponse[dict[str, Any]])
async def pause_deployment(
    deployment_id: str,
    payload: DeploymentMutateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            dep = await service.pause_deployment(
                tenant_id=str(user.organization_id),
                deployment_id=deployment_id,
                actor_id=str(user.id),
                expected_revision=payload.expected_revision,
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(dep))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/deployments/{deployment_id}/rollback", response_model=ApiResponse[dict[str, Any]])
async def rollback_deployment(
    deployment_id: str,
    payload: DeploymentMutateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            dep = await service.rollback_deployment(
                tenant_id=str(user.organization_id),
                deployment_id=deployment_id,
                actor_id=str(user.id),
                expected_revision=payload.expected_revision,
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(dep))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/deployments/{deployment_id}/health", response_model=ApiResponse[dict[str, Any]])
async def get_deployment_health(
    deployment_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            info = await service.get_health_and_history(
                tenant_id=str(user.organization_id), deployment_id=deployment_id
            )
            return ApiResponse(
                success=True,
                data={
                    "deployment": asdict(info["deployment"]),
                    "health_checks": [asdict(h) for h in info["health_checks"]],
                    "revisions": [asdict(r) for r in info["revisions"]],
                },
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/deployments/{deployment_id}/health", response_model=ApiResponse[dict[str, Any]])
async def record_deployment_health(
    deployment_id: str,
    payload: DeploymentHealthRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            snap, dep = await service.evaluate_and_record_health(
                tenant_id=str(user.organization_id),
                deployment_id=deployment_id,
                error_rate=payload.error_rate,
                citation_accuracy=payload.citation_accuracy,
                p95_latency_ms=payload.p95_latency_ms,
                sample_size=payload.sample_size,
                actor_id=str(user.id),
                incident_id=payload.incident_id,
                auto_pause_on_regression=payload.auto_pause_on_regression,
            )
            await session.commit()
            return ApiResponse(
                success=True,
                data={"health_check": asdict(snap), "deployment": asdict(dep)},
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/deployments/{deployment_id}/pin-execution", response_model=ApiResponse[dict[str, Any]])
async def pin_execution_version(
    deployment_id: str,
    payload: ExecutionPinRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = DeploymentService(session)
            pinned = await service.resolve_execution_pinning(
                tenant_id=str(user.organization_id),
                deployment_id=deployment_id,
                execution_key=payload.execution_key,
            )
            return ApiResponse(success=True, data=asdict(pinned))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc
