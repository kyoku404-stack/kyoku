"""SQLAlchemy repository for Phase 4.16 compliance evidence references."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.compliance.contracts import EvidenceReference, EvidenceStatus
from backend.app.agents.errors import GovernanceEvidenceInvalidError
from backend.app.models.agent_governance import GovernanceEvidenceModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _to_evidence(row: GovernanceEvidenceModel) -> EvidenceReference:
    collected = _ensure_utc(row.collected_at)
    expires = _ensure_utc(row.expires_at)
    return EvidenceReference(
        evidence_id=row.evidence_id,
        tenant_id=row.tenant_id,
        target_id=row.target_id,
        source_type=row.source_type,
        source_record_id=row.source_record_id,
        requirement_id=row.requirement_id,
        source_version=row.source_version,
        status=row.status,  # type: ignore[arg-type]
        collected_at=collected.isoformat() if collected else "",
        expires_at=expires.isoformat() if expires else None,
        metadata=dict(row.metadata_json or {}),
    )


class SqlAlchemyEvidenceRepository:
    """Tenant-isolated persistence for compliance evidence references."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def attach_evidence(
        self,
        *,
        tenant_id: str,
        target_id: str,
        source_type: str,
        source_record_id: str,
        requirement_id: str,
        source_version: str | None = None,
        status: EvidenceStatus = "verified",
        collected_at: datetime | None = None,
        expires_at: datetime | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> EvidenceReference:
        now = collected_at or datetime.now(UTC)
        if now.tzinfo is None:
            now = now.replace(tzinfo=UTC)
        row = GovernanceEvidenceModel(
            evidence_id=f"gov_ev_{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            target_id=target_id,
            source_type=source_type,
            source_record_id=source_record_id,
            requirement_id=requirement_id,
            source_version=source_version,
            status=status,
            collected_at=now,
            expires_at=_ensure_utc(expires_at),
            metadata_json=metadata or {},
        )
        self._session.add(row)
        await self._session.flush()
        return _to_evidence(row)

    async def get_evidence(self, *, tenant_id: str, evidence_id: str) -> EvidenceReference:
        stmt = select(GovernanceEvidenceModel).where(
            GovernanceEvidenceModel.tenant_id == tenant_id,
            GovernanceEvidenceModel.evidence_id == evidence_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise GovernanceEvidenceInvalidError(f"Evidence '{evidence_id}' not found.")
        return _to_evidence(row)

    async def list_evidence(
        self,
        *,
        tenant_id: str,
        target_id: str | None = None,
        requirement_id: str | None = None,
        status: str | None = None,
    ) -> list[EvidenceReference]:
        stmt = select(GovernanceEvidenceModel).where(
            GovernanceEvidenceModel.tenant_id == tenant_id
        )
        if target_id:
            stmt = stmt.where(GovernanceEvidenceModel.target_id == target_id)
        if requirement_id:
            stmt = stmt.where(GovernanceEvidenceModel.requirement_id == requirement_id)
        if status:
            stmt = stmt.where(GovernanceEvidenceModel.status == status)
        stmt = stmt.order_by(GovernanceEvidenceModel.collected_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_evidence(r) for r in rows]

    async def update_status(
        self, *, tenant_id: str, evidence_id: str, status: EvidenceStatus
    ) -> EvidenceReference:
        stmt = select(GovernanceEvidenceModel).where(
            GovernanceEvidenceModel.tenant_id == tenant_id,
            GovernanceEvidenceModel.evidence_id == evidence_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise GovernanceEvidenceInvalidError(f"Evidence '{evidence_id}' not found.")
        row.status = status
        await self._session.flush()
        return _to_evidence(row)
