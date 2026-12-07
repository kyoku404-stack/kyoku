"""SQLAlchemy repository for Phase 4.18 Deployments, Revisions & Health Checks."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from backend.app.agents.deployments.models import (
    Deployment,
    DeploymentHealthSnapshot,
    DeploymentRevision,
    DeploymentStatus,
    DeploymentStrategy,
)
from backend.app.agents.errors import DeploymentConflictError, DeploymentNotFoundError
from backend.app.models.agent_releases import (
    DeploymentHealthCheckModel,
    DeploymentModel,
    DeploymentRevisionModel,
    DeploymentRolloutModel,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _to_deployment(row: DeploymentModel) -> Deployment:
    created = _ensure_utc(row.created_at)
    updated = _ensure_utc(row.updated_at)
    return Deployment(
        deployment_id=row.deployment_id,
        tenant_id=row.tenant_id,
        target_id=row.target_id,
        environment=row.environment,
        release_id=row.release_id,
        status=row.status,  # type: ignore[arg-type]
        rollout_percentage=row.rollout_percentage,
        previous_release_id=row.previous_release_id,
        strategy=row.strategy,  # type: ignore[arg-type]
        revision=row.revision,
        approval_id=row.approval_id,
        actor_id=row.actor_id,
        created_at=created.isoformat() if created else None,
        updated_at=updated.isoformat() if updated else None,
    )


def _to_revision(row: DeploymentRevisionModel) -> DeploymentRevision:
    created = _ensure_utc(row.created_at)
    return DeploymentRevision(
        rev_id=row.rev_id,
        deployment_id=row.deployment_id,
        revision=row.revision,
        release_id=row.release_id,
        previous_release_id=row.previous_release_id,
        action=row.action,
        actor_id=row.actor_id,
        created_at=created.isoformat() if created else None,
    )


def _to_health(row: DeploymentHealthCheckModel) -> DeploymentHealthSnapshot:
    created = _ensure_utc(row.created_at)
    return DeploymentHealthSnapshot(
        health_id=row.health_id,
        deployment_id=row.deployment_id,
        release_id=row.release_id,
        error_rate=row.error_rate,
        citation_accuracy=row.citation_accuracy,
        p95_latency_ms=row.p95_latency_ms,
        sample_size=row.sample_size,
        healthy=row.healthy,
        incident_id=row.incident_id,
        created_at=created.isoformat() if created else None,
    )


class SqlAlchemyDeploymentRepository:
    """Tenant-isolated deployment persistence with optimistic concurrency locking."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_deployment(
        self,
        *,
        tenant_id: str,
        target_id: str,
        environment: str,
        release_id: str,
        previous_release_id: str | None,
        status: DeploymentStatus,
        strategy: DeploymentStrategy,
        rollout_percentage: int,
        approval_id: str | None,
        actor_id: str,
    ) -> Deployment:
        now = datetime.now(UTC)
        deployment_id = f"dep_{uuid.uuid4().hex[:12]}"
        row = DeploymentModel(
            deployment_id=deployment_id,
            tenant_id=tenant_id,
            target_id=target_id,
            environment=environment,
            release_id=release_id,
            previous_release_id=previous_release_id,
            status=status,
            strategy=strategy,
            rollout_percentage=rollout_percentage,
            revision=1,
            approval_id=approval_id,
            actor_id=actor_id,
            created_at=now,
            updated_at=now,
        )
        self._session.add(row)
        self._session.add(
            DeploymentRevisionModel(
                rev_id=f"deprev_{uuid.uuid4().hex[:12]}",
                tenant_id=tenant_id,
                deployment_id=deployment_id,
                revision=1,
                release_id=release_id,
                previous_release_id=previous_release_id,
                action="deployment_created",
                actor_id=actor_id,
                created_at=now,
            )
        )
        self._session.add(
            DeploymentRolloutModel(
                rollout_id=f"deprol_{uuid.uuid4().hex[:12]}",
                tenant_id=tenant_id,
                deployment_id=deployment_id,
                stage_index=1,
                target_percentage=rollout_percentage,
                status=status,
                created_at=now,
            )
        )
        await self._session.flush()
        return _to_deployment(row)

    async def get_deployment(self, *, tenant_id: str, deployment_id: str) -> Deployment:
        stmt = select(DeploymentModel).where(
            DeploymentModel.tenant_id == tenant_id,
            DeploymentModel.deployment_id == deployment_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise DeploymentNotFoundError(deployment_id)
        return _to_deployment(row)

    async def list_deployments(
        self,
        *,
        tenant_id: str,
        environment: str | None = None,
        target_id: str | None = None,
    ) -> list[Deployment]:
        stmt = select(DeploymentModel).where(DeploymentModel.tenant_id == tenant_id)
        if environment:
            stmt = stmt.where(DeploymentModel.environment == environment)
        if target_id:
            stmt = stmt.where(DeploymentModel.target_id == target_id)
        stmt = stmt.order_by(DeploymentModel.created_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_deployment(r) for r in rows]

    async def mutate_deployment(
        self,
        *,
        tenant_id: str,
        deployment_id: str,
        expected_revision: int | None,
        new_status: DeploymentStatus,
        new_rollout_percentage: int,
        new_release_id: str | None = None,
        new_previous_release_id: str | None = None,
        action: str,
        actor_id: str,
        approval_id: str | None = None,
    ) -> Deployment:
        stmt = select(DeploymentModel).where(
            DeploymentModel.tenant_id == tenant_id,
            DeploymentModel.deployment_id == deployment_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise DeploymentNotFoundError(deployment_id)
        if expected_revision is not None and row.revision != expected_revision:
            raise DeploymentConflictError(deployment_id, expected_revision, row.revision)

        now = datetime.now(UTC)
        if new_release_id is not None:
            row.release_id = new_release_id
        if new_previous_release_id is not None:
            row.previous_release_id = new_previous_release_id
        if approval_id is not None:
            row.approval_id = approval_id
        row.status = new_status
        row.rollout_percentage = new_rollout_percentage
        row.revision += 1
        row.actor_id = actor_id
        row.updated_at = now

        self._session.add(
            DeploymentRevisionModel(
                rev_id=f"deprev_{uuid.uuid4().hex[:12]}",
                tenant_id=tenant_id,
                deployment_id=deployment_id,
                revision=row.revision,
                release_id=row.release_id,
                previous_release_id=row.previous_release_id,
                action=action,
                actor_id=actor_id,
                created_at=now,
            )
        )
        self._session.add(
            DeploymentRolloutModel(
                rollout_id=f"deprol_{uuid.uuid4().hex[:12]}",
                tenant_id=tenant_id,
                deployment_id=deployment_id,
                stage_index=row.revision,
                target_percentage=new_rollout_percentage,
                status=new_status,
                created_at=now,
            )
        )
        await self._session.flush()
        return _to_deployment(row)

    async def record_health_check(
        self,
        *,
        tenant_id: str,
        deployment_id: str,
        release_id: str,
        error_rate: float,
        citation_accuracy: float,
        p95_latency_ms: float,
        sample_size: int,
        healthy: bool,
        incident_id: str | None = None,
    ) -> DeploymentHealthSnapshot:
        row = DeploymentHealthCheckModel(
            health_id=f"dephlt_{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            deployment_id=deployment_id,
            release_id=release_id,
            error_rate=error_rate,
            citation_accuracy=citation_accuracy,
            p95_latency_ms=p95_latency_ms,
            sample_size=sample_size,
            healthy=healthy,
            incident_id=incident_id,
            created_at=datetime.now(UTC),
        )
        self._session.add(row)
        await self._session.flush()
        return _to_health(row)

    async def list_health_checks(
        self, *, tenant_id: str, deployment_id: str
    ) -> list[DeploymentHealthSnapshot]:
        stmt = (
            select(DeploymentHealthCheckModel)
            .where(
                DeploymentHealthCheckModel.tenant_id == tenant_id,
                DeploymentHealthCheckModel.deployment_id == deployment_id,
            )
            .order_by(DeploymentHealthCheckModel.created_at.desc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_health(r) for r in rows]

    async def list_revisions(
        self, *, tenant_id: str, deployment_id: str
    ) -> list[DeploymentRevision]:
        stmt = (
            select(DeploymentRevisionModel)
            .where(
                DeploymentRevisionModel.tenant_id == tenant_id,
                DeploymentRevisionModel.deployment_id == deployment_id,
            )
            .order_by(DeploymentRevisionModel.revision.asc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_revision(r) for r in rows]
