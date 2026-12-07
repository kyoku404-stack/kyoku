"""SQLAlchemy repository for Phase 4.16 Risk Register & Mitigations."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from backend.app.agents.errors import GovernanceRiskNotFoundError
from backend.app.agents.risk.contracts import (
    RiskAcceptance,
    RiskMitigation,
    RiskRecord,
    RiskStatus,
)
from backend.app.agents.risk.scoring import classify_risk_severity, compute_risk_score
from backend.app.models.agent_governance import RiskMitigationModel, RiskRegisterModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    dt = datetime.fromisoformat(value)
    return _ensure_utc(dt)


def _to_risk_record(row: RiskRegisterModel) -> RiskRecord:
    acceptance: RiskAcceptance | None = None
    if row.acceptance_details:
        acceptance = RiskAcceptance(
            accepted_by=str(row.acceptance_details.get("accepted_by", "")),
            accepted_at=str(row.acceptance_details.get("accepted_at", "")),
            expires_at=row.acceptance_details.get("expires_at"),
            conditions=str(row.acceptance_details.get("conditions", "")),
        )
    created_dt = _ensure_utc(row.created_at)
    updated_dt = _ensure_utc(row.updated_at)
    due_dt = _ensure_utc(row.review_due_at)
    return RiskRecord(
        risk_id=row.risk_id,
        tenant_id=row.tenant_id,
        target_type=row.target_type,
        target_id=row.target_id,
        title=row.title,
        description=row.description,
        likelihood=row.likelihood,
        impact=row.impact,
        owner_id=row.owner_id,
        status=row.status,  # type: ignore[arg-type]
        inherent_score=row.inherent_score,
        residual_score=row.residual_score,
        severity=row.severity,  # type: ignore[arg-type]
        review_due_at=due_dt.isoformat() if due_dt else None,
        acceptance=acceptance,
        created_at=created_dt.isoformat() if created_dt else None,
        updated_at=updated_dt.isoformat() if updated_dt else None,
    )


def _to_mitigation(row: RiskMitigationModel) -> RiskMitigation:
    due_dt = _ensure_utc(row.due_date)
    completed_dt = _ensure_utc(row.completed_at)
    created_dt = _ensure_utc(row.created_at)
    return RiskMitigation(
        mitigation_id=row.mitigation_id,
        tenant_id=row.tenant_id,
        risk_id=row.risk_id,
        action_plan=row.action_plan,
        owner_id=row.owner_id,
        due_date=due_dt.isoformat() if due_dt else None,
        status=row.status,  # type: ignore[arg-type]
        completed_at=completed_dt.isoformat() if completed_dt else None,
        created_at=created_dt.isoformat() if created_dt else None,
    )


class SqlAlchemyRiskRepository:
    """Tenant-isolated repository for AI risk records and mitigations."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_risk(
        self,
        *,
        tenant_id: str,
        target_type: str,
        target_id: str,
        title: str,
        description: str,
        likelihood: int,
        impact: int,
        owner_id: str | None = None,
        status: RiskStatus = "identified",
        review_due_at: str | None = None,
    ) -> RiskRecord:
        score = compute_risk_score(likelihood, impact)
        severity = classify_risk_severity(score)
        now = datetime.now(UTC)
        row = RiskRegisterModel(
            risk_id=f"risk_{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            target_type=target_type,
            target_id=target_id,
            title=title,
            description=description,
            likelihood=likelihood,
            impact=impact,
            inherent_score=score,
            residual_score=score,
            severity=severity,
            owner_id=owner_id,
            status=status,
            review_due_at=_parse_dt(review_due_at),
            created_at=now,
            updated_at=now,
        )
        self._session.add(row)
        await self._session.flush()
        return _to_risk_record(row)

    async def get_risk(self, *, tenant_id: str, risk_id: str) -> RiskRecord:
        stmt = select(RiskRegisterModel).where(
            RiskRegisterModel.tenant_id == tenant_id,
            RiskRegisterModel.risk_id == risk_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise GovernanceRiskNotFoundError(risk_id)
        return _to_risk_record(row)

    async def list_risks(
        self,
        *,
        tenant_id: str,
        target_id: str | None = None,
        status: str | None = None,
        severity: str | None = None,
    ) -> list[RiskRecord]:
        stmt = select(RiskRegisterModel).where(RiskRegisterModel.tenant_id == tenant_id)
        if target_id:
            stmt = stmt.where(RiskRegisterModel.target_id == target_id)
        if status:
            stmt = stmt.where(RiskRegisterModel.status == status)
        if severity:
            stmt = stmt.where(RiskRegisterModel.severity == severity)
        stmt = stmt.order_by(RiskRegisterModel.residual_score.desc(), RiskRegisterModel.created_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_risk_record(r) for r in rows]

    async def update_risk(
        self,
        *,
        tenant_id: str,
        risk_id: str,
        likelihood: int | None = None,
        impact: int | None = None,
        residual_score: int | None = None,
        owner_id: str | None = None,
        status: RiskStatus | None = None,
        review_due_at: str | None = None,
        acceptance: RiskAcceptance | None = None,
    ) -> RiskRecord:
        stmt = select(RiskRegisterModel).where(
            RiskRegisterModel.tenant_id == tenant_id,
            RiskRegisterModel.risk_id == risk_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise GovernanceRiskNotFoundError(risk_id)

        if likelihood is not None:
            row.likelihood = likelihood
        if impact is not None:
            row.impact = impact
        if likelihood is not None or impact is not None:
            new_score = compute_risk_score(row.likelihood, row.impact)
            row.inherent_score = new_score
            if residual_score is None:
                row.residual_score = new_score
        if residual_score is not None:
            row.residual_score = max(1, min(25, residual_score))

        row.severity = classify_risk_severity(row.residual_score)

        if owner_id is not None:
            row.owner_id = owner_id
        if status is not None:
            row.status = status
        if review_due_at is not None:
            row.review_due_at = _parse_dt(review_due_at)
        if acceptance is not None:
            row.acceptance_details = {
                "accepted_by": acceptance.accepted_by,
                "accepted_at": acceptance.accepted_at,
                "expires_at": acceptance.expires_at,
                "conditions": acceptance.conditions,
            }
            if status is None:
                row.status = "accepted"

        row.updated_at = datetime.now(UTC)
        await self._session.flush()
        return _to_risk_record(row)

    async def add_mitigation(
        self,
        *,
        tenant_id: str,
        risk_id: str,
        action_plan: str,
        owner_id: str | None = None,
        due_date: str | None = None,
    ) -> RiskMitigation:
        # Ensure risk exists in tenant
        await self.get_risk(tenant_id=tenant_id, risk_id=risk_id)
        row = RiskMitigationModel(
            mitigation_id=f"mit_{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            risk_id=risk_id,
            action_plan=action_plan,
            owner_id=owner_id,
            due_date=_parse_dt(due_date),
            status="planned",
            created_at=datetime.now(UTC),
        )
        self._session.add(row)
        await self._session.flush()
        return _to_mitigation(row)

    async def list_mitigations(self, *, tenant_id: str, risk_id: str | None = None) -> list[RiskMitigation]:
        stmt = select(RiskMitigationModel).where(RiskMitigationModel.tenant_id == tenant_id)
        if risk_id:
            stmt = stmt.where(RiskMitigationModel.risk_id == risk_id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_mitigation(r) for r in rows]
