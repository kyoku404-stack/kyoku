"""KEEP Phase 4.16 — Agent Governance, Compliance & Risk Management FastAPI Endpoints."""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.errors import AgentLayerError
from backend.app.agents.governance.contracts import GovernanceDecisionStatus
from backend.app.agents.governance.service import GovernanceService
from backend.app.agents.risk.contracts import RiskAcceptance, RiskStatus
from backend.app.api.dependencies.auth import AuthenticatedUser
from backend.app.api.dependencies.authorization import require_permission
from backend.app.core.exceptions import AppException
from backend.app.db.session import async_session_factory
from backend.app.schemas.envelope import ApiResponse
from backend.app.services.ai.interfaces import AIPermission
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/governance", tags=["Agent Governance, Compliance & Risk"])


class TargetRegisterRequest(BaseModel):
    target_type: str = Field(..., pattern="^(agent|tool|workflow)$")
    external_ref_id: str = Field(..., min_length=1, max_length=128)
    name: str = Field(..., min_length=1, max_length=255)
    purpose: str = Field(..., min_length=1)
    owner_id: str | None = None
    intended_users: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AssessmentCreateRequest(BaseModel):
    target_id: str = Field(..., min_length=1, max_length=128)


class DecisionCreateRequest(BaseModel):
    target_id: str = Field(..., min_length=1, max_length=128)
    status: GovernanceDecisionStatus
    rationale: str = Field(..., min_length=1)
    conditions: list[str] = Field(default_factory=list)
    review_due_at: str | None = None


class DecisionSuspendRequest(BaseModel):
    rationale: str = Field(..., min_length=1)


class RiskCreateRequest(BaseModel):
    target_type: str = Field(..., pattern="^(agent|tool|workflow)$")
    target_id: str = Field(..., min_length=1, max_length=128)
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    likelihood: int = Field(..., ge=1, le=5)
    impact: int = Field(..., ge=1, le=5)
    owner_id: str | None = None
    status: RiskStatus = "identified"
    review_due_at: str | None = None


class RiskUpdateRequest(BaseModel):
    likelihood: int | None = Field(default=None, ge=1, le=5)
    impact: int | None = Field(default=None, ge=1, le=5)
    residual_score: int | None = Field(default=None, ge=1, le=25)
    owner_id: str | None = None
    status: RiskStatus | None = None
    review_due_at: str | None = None
    acceptance_conditions: str | None = None
    acceptance_expires_at: str | None = None
    mitigation_plan: str | None = None
    mitigation_due_date: str | None = None


class EvidenceAttachRequest(BaseModel):
    target_id: str = Field(..., min_length=1, max_length=128)
    source_type: str = Field(..., min_length=1, max_length=64)
    source_record_id: str = Field(..., min_length=1, max_length=128)
    requirement_id: str = Field(..., min_length=1, max_length=128)
    source_version: str | None = None
    collected_at: str | None = None
    expires_at: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReportCreateRequest(BaseModel):
    target_id: str = Field(..., min_length=1, max_length=128)


class ActivationCheckRequest(BaseModel):
    operation_context: dict[str, Any] = Field(default_factory=dict)


def _raise_app_exc(exc: AgentLayerError) -> AppException:
    return AppException(
        message=str(exc),
        code=exc.code.value,
        status_code=exc.http_status,
        details=exc.details,
    )


@router.get("/targets", response_model=ApiResponse[list[dict[str, Any]]])
async def list_governance_targets(
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[dict[str, Any]]]:
    async with async_session_factory() as session:
        service = GovernanceService(session)
        targets = await service.list_targets(tenant_id=str(user.organization_id))
        return ApiResponse(success=True, data=[asdict(t) for t in targets])


@router.post(
    "/targets",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def register_governance_target(
    payload: TargetRegisterRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            target = await service.register_target(
                tenant_id=str(user.organization_id),
                target_type=payload.target_type,
                external_ref_id=payload.external_ref_id,
                name=payload.name,
                purpose=payload.purpose,
                owner_id=payload.owner_id or str(user.id),
                intended_users=payload.intended_users,
                metadata=payload.metadata,
                actor_id=str(user.id),
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(target))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/targets/{target_id}", response_model=ApiResponse[dict[str, Any]])
async def get_governance_target_profile(
    target_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            profile = await service.get_target_profile(
                tenant_id=str(user.organization_id), target_id=target_id
            )
            return ApiResponse(
                success=True,
                data={
                    "target": asdict(profile["target"]),
                    "applicable_requirements": [
                        asdict(r) for r in profile["applicable_requirements"]
                    ],
                    "latest_assessment": (
                        asdict(profile["latest_assessment"])
                        if profile["latest_assessment"]
                        else None
                    ),
                    "latest_decision": (
                        asdict(profile["latest_decision"])
                        if profile["latest_decision"]
                        else None
                    ),
                    "risks": [asdict(r) for r in profile["risks"]],
                    "evidence": [asdict(e) for e in profile["evidence"]],
                },
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/targets/{target_id}/verify-activation", response_model=ApiResponse[dict[str, Any]])
async def verify_target_activation(
    target_id: str,
    payload: ActivationCheckRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            target = await service.verify_activation(
                tenant_id=str(user.organization_id),
                target_id=target_id,
                operation_context=payload.operation_context,
            )
            return ApiResponse(
                success=True,
                data={
                    "allowed": True,
                    "target_id": target.target_id,
                    "activation_status": target.activation_status,
                },
            )
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/requirements", response_model=ApiResponse[list[dict[str, Any]]])
async def list_governance_requirements(
    target_id: str | None = Query(default=None),
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[dict[str, Any]]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            if target_id:
                profile = await service.get_target_profile(
                    tenant_id=str(user.organization_id), target_id=target_id
                )
                reqs = profile["applicable_requirements"]
            else:
                reqs = service.list_requirements()
            return ApiResponse(success=True, data=[asdict(r) for r in reqs])
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post(
    "/assessments",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def create_governance_assessment(
    payload: AssessmentCreateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            assessment = await service.run_assessment(
                tenant_id=str(user.organization_id),
                target_id=payload.target_id,
                actor_id=str(user.id),
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(assessment))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/assessments/{assessment_id}", response_model=ApiResponse[dict[str, Any]])
async def get_governance_assessment(
    assessment_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            assessment = await service.get_assessment(
                tenant_id=str(user.organization_id), assessment_id=assessment_id
            )
            return ApiResponse(success=True, data=asdict(assessment))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/decisions", response_model=ApiResponse[list[dict[str, Any]]])
async def list_governance_decisions(
    target_id: str | None = Query(default=None),
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[list[dict[str, Any]]]:
    async with async_session_factory() as session:
        service = GovernanceService(session)
        decisions = await service.list_decisions(
            tenant_id=str(user.organization_id), target_id=target_id
        )
        return ApiResponse(success=True, data=[asdict(d) for d in decisions])


@router.post(
    "/decisions",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def create_governance_decision(
    payload: DecisionCreateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            decision = await service.record_decision(
                tenant_id=str(user.organization_id),
                target_id=payload.target_id,
                status=payload.status,
                reviewer_id=str(user.id),
                rationale=payload.rationale,
                conditions=payload.conditions,
                review_due_at=payload.review_due_at,
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(decision))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/decisions/{decision_id}/suspend", response_model=ApiResponse[dict[str, Any]])
async def suspend_governance_decision(
    decision_id: str,
    payload: DecisionSuspendRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            decision = await service.suspend_decision(
                tenant_id=str(user.organization_id),
                decision_id=decision_id,
                reviewer_id=str(user.id),
                rationale=payload.rationale,
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(decision))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/risks", response_model=ApiResponse[list[dict[str, Any]]])
async def list_risks(
    target_id: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[list[dict[str, Any]]]:
    async with async_session_factory() as session:
        service = GovernanceService(session)
        risks = await service.list_risks(
            tenant_id=str(user.organization_id),
            target_id=target_id,
            status=status_filter,
            severity=severity,
        )
        return ApiResponse(success=True, data=[asdict(r) for r in risks])


@router.post(
    "/risks",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def create_risk(
    payload: RiskCreateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            risk = await service.create_risk(
                tenant_id=str(user.organization_id),
                target_type=payload.target_type,
                target_id=payload.target_id,
                title=payload.title,
                description=payload.description,
                likelihood=payload.likelihood,
                impact=payload.impact,
                owner_id=payload.owner_id,
                status=payload.status,
                review_due_at=payload.review_due_at,
                actor_id=str(user.id),
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(risk))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.patch("/risks/{risk_id}", response_model=ApiResponse[dict[str, Any]])
async def update_risk(
    risk_id: str,
    payload: RiskUpdateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        acceptance = None
        if payload.acceptance_conditions is not None:
            acceptance = RiskAcceptance(
                accepted_by=str(user.id),
                accepted_at=datetime.now(UTC).isoformat(),
                expires_at=payload.acceptance_expires_at,
                conditions=payload.acceptance_conditions,
            )
        async with async_session_factory() as session:
            service = GovernanceService(session)
            risk, mitigation = await service.update_risk(
                tenant_id=str(user.organization_id),
                risk_id=risk_id,
                actor_id=str(user.id),
                likelihood=payload.likelihood,
                impact=payload.impact,
                residual_score=payload.residual_score,
                owner_id=payload.owner_id,
                status=payload.status,
                review_due_at=payload.review_due_at,
                acceptance=acceptance,
                mitigation_plan=payload.mitigation_plan,
                mitigation_due_date=payload.mitigation_due_date,
            )
            await session.commit()
            data = asdict(risk)
            if mitigation is not None:
                data["mitigation"] = asdict(mitigation)
            return ApiResponse(success=True, data=data)
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.get("/evidence", response_model=ApiResponse[list[dict[str, Any]]])
async def list_evidence(
    target_id: str | None = Query(default=None),
    requirement_id: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[list[dict[str, Any]]]:
    async with async_session_factory() as session:
        service = GovernanceService(session)
        items = await service.list_evidence(
            tenant_id=str(user.organization_id),
            target_id=target_id,
            requirement_id=requirement_id,
            status=status_filter,
        )
        return ApiResponse(success=True, data=[asdict(e) for e in items])


@router.post(
    "/evidence",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
async def attach_evidence(
    payload: EvidenceAttachRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        collected_dt = datetime.fromisoformat(payload.collected_at) if payload.collected_at else None
        expires_dt = datetime.fromisoformat(payload.expires_at) if payload.expires_at else None
        async with async_session_factory() as session:
            service = GovernanceService(session)
            evidence = await service.attach_evidence(
                tenant_id=str(user.organization_id),
                target_id=payload.target_id,
                source_type=payload.source_type,
                source_record_id=payload.source_record_id,
                requirement_id=payload.requirement_id,
                source_version=payload.source_version,
                collected_at=collected_dt,
                expires_at=expires_dt,
                metadata=payload.metadata,
                actor_id=str(user.id),
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(evidence))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/evidence/{evidence_id}/stale", response_model=ApiResponse[dict[str, Any]])
async def mark_evidence_stale(
    evidence_id: str,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_MANAGE)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            evidence = await service.mark_evidence_stale(
                tenant_id=str(user.organization_id),
                evidence_id=evidence_id,
                actor_id=str(user.id),
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(evidence))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc


@router.post("/reports", response_model=ApiResponse[dict[str, Any]])
async def generate_report(
    payload: ReportCreateRequest,
    user: AuthenticatedUser = Depends(require_permission(AIPermission.AGENT_VIEW)),
) -> ApiResponse[dict[str, Any]]:
    try:
        async with async_session_factory() as session:
            service = GovernanceService(session)
            report = await service.generate_report(
                tenant_id=str(user.organization_id),
                target_id=payload.target_id,
                actor_id=str(user.id),
            )
            await session.commit()
            return ApiResponse(success=True, data=asdict(report))
    except AgentLayerError as exc:
        raise _raise_app_exc(exc) from exc
