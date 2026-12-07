"""SQLAlchemy repository for Phase 4.18 immutable releases & validation results."""

from __future__ import annotations

import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.errors import ReleaseAlreadyExistsError, ReleaseNotFoundError
from backend.app.agents.release_validation.results import (
    GateCheckOutcome,
    ReleaseValidationResult,
)
from backend.app.agents.releases.contracts import AgentReleaseManifest, ReleaseStatus
from backend.app.models.agent_releases import (
    AgentReleaseModel,
    ReleaseArtifactModel,
    ReleaseAuditEventModel,
    ReleaseValidationCheckModel,
    ReleaseValidationRunModel,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _to_manifest(row: AgentReleaseModel) -> AgentReleaseManifest:
    created = _ensure_utc(row.created_at)
    return AgentReleaseManifest(
        release_id=row.release_id,
        tenant_id=row.tenant_id,
        agent_id=row.agent_id,
        version=row.version,
        artifact_digest=row.artifact_digest,
        prompt_digest=row.prompt_digest,
        config_digest=row.config_digest,
        tool_versions=tuple(row.tool_versions or ()),
        workflow_version=row.workflow_version,
        created_by=row.created_by,
        created_at=created.isoformat() if created else "",
        status=row.status,  # type: ignore[arg-type]
        model_provider=row.model_provider,
        model_name=row.model_name,
        required_permissions=tuple(row.required_permissions or ()),
        contract_version=row.contract_version,
        metadata=dict(row.metadata_json or {}),
    )


class SqlAlchemyReleaseRepository:
    """Tenant-isolated persistence for immutable releases & validation runs."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def record_audit(
        self,
        *,
        tenant_id: str,
        entity_type: str,
        entity_id: str,
        action: str,
        actor_id: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        self._session.add(
            ReleaseAuditEventModel(
                event_id=f"relaud_{uuid.uuid4().hex[:12]}",
                tenant_id=tenant_id,
                entity_type=entity_type,
                entity_id=entity_id,
                action=action,
                actor_id=actor_id,
                details=details or {},
                created_at=datetime.now(UTC),
            )
        )
        await self._session.flush()

    async def register_release(
        self, manifest: AgentReleaseManifest, *, actor_id: str
    ) -> AgentReleaseManifest:
        stmt = select(AgentReleaseModel).where(
            AgentReleaseModel.tenant_id == manifest.tenant_id,
            AgentReleaseModel.agent_id == manifest.agent_id,
            AgentReleaseModel.version == manifest.version,
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            raise ReleaseAlreadyExistsError(manifest.agent_id, manifest.version)

        now = datetime.now(UTC)
        row = AgentReleaseModel(
            release_id=manifest.release_id,
            tenant_id=manifest.tenant_id,
            agent_id=manifest.agent_id,
            version=manifest.version,
            status=manifest.status,
            artifact_digest=manifest.artifact_digest,
            prompt_digest=manifest.prompt_digest,
            config_digest=manifest.config_digest,
            tool_versions=list(manifest.tool_versions),
            workflow_version=manifest.workflow_version,
            model_provider=manifest.model_provider,
            model_name=manifest.model_name,
            required_permissions=list(manifest.required_permissions),
            contract_version=manifest.contract_version,
            metadata_json=manifest.metadata,
            created_by=manifest.created_by,
            created_at=now,
        )
        self._session.add(row)
        self._session.add(
            ReleaseArtifactModel(
                artifact_id=f"relart_{uuid.uuid4().hex[:12]}",
                tenant_id=manifest.tenant_id,
                release_id=manifest.release_id,
                artifact_type="agent_manifest",
                digest=manifest.artifact_digest,
                manifest_json=asdict(manifest),
                created_at=now,
            )
        )
        await self._session.flush()
        await self.record_audit(
            tenant_id=manifest.tenant_id,
            entity_type="release",
            entity_id=manifest.release_id,
            action="release_registered",
            actor_id=actor_id,
            details={"artifact_digest": manifest.artifact_digest},
        )
        return _to_manifest(row)

    async def get_release(self, *, tenant_id: str, release_id: str) -> AgentReleaseManifest:
        stmt = select(AgentReleaseModel).where(
            AgentReleaseModel.tenant_id == tenant_id,
            AgentReleaseModel.release_id == release_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise ReleaseNotFoundError(release_id)
        return _to_manifest(row)

    async def list_releases(
        self, *, tenant_id: str, agent_id: str | None = None
    ) -> list[AgentReleaseManifest]:
        stmt = select(AgentReleaseModel).where(AgentReleaseModel.tenant_id == tenant_id)
        if agent_id:
            stmt = stmt.where(AgentReleaseModel.agent_id == agent_id)
        stmt = stmt.order_by(AgentReleaseModel.created_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_manifest(r) for r in rows]

    async def update_status(
        self, *, tenant_id: str, release_id: str, status: ReleaseStatus
    ) -> AgentReleaseManifest:
        stmt = select(AgentReleaseModel).where(
            AgentReleaseModel.tenant_id == tenant_id,
            AgentReleaseModel.release_id == release_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise ReleaseNotFoundError(release_id)
        row.status = status
        await self._session.flush()
        return _to_manifest(row)

    async def save_validation_result(
        self,
        *,
        tenant_id: str,
        result: ReleaseValidationResult,
        actor_id: str,
    ) -> ReleaseValidationResult:
        run_id = f"relval_{uuid.uuid4().hex[:12]}"
        now = datetime.now(UTC)
        self._session.add(
            ReleaseValidationRunModel(
                run_id=run_id,
                tenant_id=tenant_id,
                release_id=result.release_id,
                status=result.status,
                evaluation_run_id=result.evaluation_run_id,
                validated_at=now,
            )
        )
        for check in result.check_outcomes:
            self._session.add(
                ReleaseValidationCheckModel(
                    check_id=f"relchk_{uuid.uuid4().hex[:12]}",
                    tenant_id=tenant_id,
                    run_id=run_id,
                    gate_name=check.gate_name,
                    passed=check.passed,
                    details=check.details,
                    created_at=now,
                )
            )
        new_status: ReleaseStatus = "validated" if result.status == "passed" else "failed"
        await self.update_status(tenant_id=tenant_id, release_id=result.release_id, status=new_status)
        await self.record_audit(
            tenant_id=tenant_id,
            entity_type="release",
            entity_id=result.release_id,
            action=f"validation_{result.status}",
            actor_id=actor_id,
            details={"checks_failed": list(result.checks_failed)},
        )
        return result

    async def get_latest_validation(
        self, *, tenant_id: str, release_id: str
    ) -> ReleaseValidationResult | None:
        await self.get_release(tenant_id=tenant_id, release_id=release_id)
        stmt = (
            select(ReleaseValidationRunModel)
            .where(
                ReleaseValidationRunModel.tenant_id == tenant_id,
                ReleaseValidationRunModel.release_id == release_id,
            )
            .order_by(ReleaseValidationRunModel.validated_at.desc())
            .limit(1)
        )
        run = (await self._session.execute(stmt)).scalar_one_or_none()
        if run is None:
            return None
        chk_stmt = select(ReleaseValidationCheckModel).where(
            ReleaseValidationCheckModel.tenant_id == tenant_id,
            ReleaseValidationCheckModel.run_id == run.run_id,
        )
        checks = (await self._session.execute(chk_stmt)).scalars().all()
        outcomes = tuple(
            GateCheckOutcome(gate_name=c.gate_name, passed=c.passed, details=c.details)
            for c in checks
        )
        validated = _ensure_utc(run.validated_at)
        return ReleaseValidationResult(
            release_id=run.release_id,
            status=run.status,  # type: ignore[arg-type]
            checks_passed=tuple(o.gate_name for o in outcomes if o.passed),
            checks_failed=tuple(o.gate_name for o in outcomes if not o.passed),
            evaluation_run_id=run.evaluation_run_id,
            validated_at=validated.isoformat() if validated else "",
            check_outcomes=outcomes,
        )
