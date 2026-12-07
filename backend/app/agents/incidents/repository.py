"""SQLAlchemy repository for Phase 4.17 Incidents, Signals, Timelines, Verifications & Postmortems."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.errors import (
    IncidentNotFoundError,
    IncidentVerificationRequiredError,
)
from backend.app.agents.incident_detection.contracts import IncidentSignal
from backend.app.agents.incidents.contracts import (
    Incident,
    IncidentEvent,
    IncidentPostmortem,
    IncidentResourceLink,
    IncidentSeverity,
    IncidentStatus,
    IncidentVerification,
)
from backend.app.agents.incidents.lifecycle import validate_incident_transition
from backend.app.models.agent_incidents import (
    IncidentEventModel,
    IncidentModel,
    IncidentPostmortemModel,
    IncidentResourceLinkModel,
    IncidentSignalModel,
    IncidentVerificationModel,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _to_incident(row: IncidentModel) -> Incident:
    created = _ensure_utc(row.created_at)
    updated = _ensure_utc(row.updated_at)
    return Incident(
        incident_id=row.incident_id,
        tenant_id=row.tenant_id,
        title=row.title,
        description=row.description,
        severity=row.severity,  # type: ignore[arg-type]
        status=row.status,  # type: ignore[arg-type]
        source_type=row.source_type,
        source_id=row.source_id,
        owner_id=row.owner_id,
        category=row.category,
        fingerprint=row.fingerprint,
        correlation_id=row.correlation_id,
        version=row.version,
        signal_count=row.signal_count,
        created_at=created.isoformat() if created else None,
        updated_at=updated.isoformat() if updated else None,
    )


def _to_event(row: IncidentEventModel) -> IncidentEvent:
    created = _ensure_utc(row.created_at)
    return IncidentEvent(
        event_id=row.event_id,
        tenant_id=row.tenant_id,
        incident_id=row.incident_id,
        event_type=row.event_type,
        actor_id=row.actor_id,
        summary=row.summary,
        details=dict(row.details or {}),
        created_at=created.isoformat() if created else None,
    )


def _to_link(row: IncidentResourceLinkModel) -> IncidentResourceLink:
    created = _ensure_utc(row.created_at)
    return IncidentResourceLink(
        link_id=row.link_id,
        tenant_id=row.tenant_id,
        incident_id=row.incident_id,
        resource_type=row.resource_type,
        resource_id=row.resource_id,
        impact_level=row.impact_level,
        created_at=created.isoformat() if created else None,
    )


def _to_verification(row: IncidentVerificationModel) -> IncidentVerification:
    created = _ensure_utc(row.created_at)
    return IncidentVerification(
        verification_id=row.verification_id,
        tenant_id=row.tenant_id,
        incident_id=row.incident_id,
        verified_by=row.verified_by,
        passed=row.passed,
        evidence_summary=row.evidence_summary,
        checks=dict(row.checks or {}),
        created_at=created.isoformat() if created else None,
    )


def _to_postmortem(row: IncidentPostmortemModel) -> IncidentPostmortem:
    created = _ensure_utc(row.created_at)
    return IncidentPostmortem(
        postmortem_id=row.postmortem_id,
        tenant_id=row.tenant_id,
        incident_id=row.incident_id,
        root_cause=row.root_cause,
        impact_summary=row.impact_summary,
        corrective_actions=tuple(row.corrective_actions or ()),
        lessons_learned=row.lessons_learned,
        author_id=row.author_id,
        created_at=created.isoformat() if created else None,
    )


class SqlAlchemyIncidentRepository:
    """Tenant-isolated repository for incident lifecycle, signals, timelines & postmortems."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def append_event(
        self,
        *,
        tenant_id: str,
        incident_id: str,
        event_type: str,
        actor_id: str,
        summary: str,
        details: dict[str, Any] | None = None,
    ) -> IncidentEvent:
        row = IncidentEventModel(
            event_id=f"incevt_{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            incident_id=incident_id,
            event_type=event_type,
            actor_id=actor_id,
            summary=summary,
            details=details or {},
            created_at=datetime.now(UTC),
        )
        self._session.add(row)
        await self._session.flush()
        return _to_event(row)

    async def link_resource(
        self,
        *,
        tenant_id: str,
        incident_id: str,
        resource_type: str,
        resource_id: str,
        impact_level: str = "affected",
    ) -> IncidentResourceLink:
        stmt = select(IncidentResourceLinkModel).where(
            IncidentResourceLinkModel.tenant_id == tenant_id,
            IncidentResourceLinkModel.incident_id == incident_id,
            IncidentResourceLinkModel.resource_type == resource_type,
            IncidentResourceLinkModel.resource_id == resource_id,
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            return _to_link(existing)
        row = IncidentResourceLinkModel(
            link_id=f"inclnk_{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            incident_id=incident_id,
            resource_type=resource_type,
            resource_id=resource_id,
            impact_level=impact_level,
            created_at=datetime.now(UTC),
        )
        self._session.add(row)
        await self._session.flush()
        return _to_link(row)

    async def find_active_by_fingerprint_or_correlation(
        self,
        *,
        tenant_id: str,
        fingerprint: str,
        correlation_id: str | None = None,
    ) -> IncidentModel | None:
        stmt = (
            select(IncidentModel)
            .where(
                IncidentModel.tenant_id == tenant_id,
                IncidentModel.status.notin_(["resolved", "closed"]),
                IncidentModel.fingerprint == fingerprint,
            )
            .order_by(IncidentModel.created_at.desc())
            .limit(1)
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is not None:
            return row
        if correlation_id:
            corr_stmt = (
                select(IncidentModel)
                .where(
                    IncidentModel.tenant_id == tenant_id,
                    IncidentModel.status.notin_(["resolved", "closed"]),
                    IncidentModel.correlation_id == correlation_id,
                )
                .order_by(IncidentModel.created_at.desc())
                .limit(1)
            )
            return (await self._session.execute(corr_stmt)).scalar_one_or_none()
        return None

    async def create_incident(
        self,
        *,
        tenant_id: str,
        title: str,
        description: str,
        severity: IncidentSeverity,
        category: str,
        source_type: str,
        source_id: str,
        actor_id: str,
        owner_id: str | None = None,
        fingerprint: str = "",
        correlation_id: str | None = None,
    ) -> Incident:
        now = datetime.now(UTC)
        incident_id = f"inc_{uuid.uuid4().hex[:12]}"
        row = IncidentModel(
            incident_id=incident_id,
            tenant_id=tenant_id,
            title=title,
            description=description,
            severity=severity,
            status="open",
            category=category,
            source_type=source_type,
            source_id=source_id,
            owner_id=owner_id,
            fingerprint=fingerprint,
            correlation_id=correlation_id,
            version=1,
            signal_count=1,
            created_at=now,
            updated_at=now,
        )
        self._session.add(row)
        await self._session.flush()
        await self.append_event(
            tenant_id=tenant_id,
            incident_id=incident_id,
            event_type="incident_created",
            actor_id=actor_id,
            summary=f"Incident created ({severity}): {title}",
            details={"source_type": source_type, "source_id": source_id},
        )
        return _to_incident(row)

    async def attach_signal(
        self,
        *,
        incident_row: IncidentModel,
        signal: IncidentSignal,
        fingerprint: str,
        actor_id: str,
        increment_count: bool = True,
    ) -> None:
        now = datetime.now(UTC)
        if increment_count:
            incident_row.signal_count += 1
            incident_row.version += 1
            incident_row.updated_at = now
        self._session.add(
            IncidentSignalModel(
                signal_id=signal.signal_id,
                tenant_id=signal.tenant_id,
                incident_id=incident_row.incident_id,
                source=signal.source,
                signal_type=signal.signal_type,
                resource_type=signal.resource_type,
                resource_id=signal.resource_id,
                fingerprint=fingerprint,
                correlation_id=signal.correlation_id,
                occurred_at=_ensure_utc(datetime.fromisoformat(signal.occurred_at)) or now,
                details=signal.details,
            )
        )
        await self.link_resource(
            tenant_id=signal.tenant_id,
            incident_id=incident_row.incident_id,
            resource_type=signal.resource_type,
            resource_id=signal.resource_id,
        )
        await self.append_event(
            tenant_id=signal.tenant_id,
            incident_id=incident_row.incident_id,
            event_type="signal_ingested",
            actor_id=actor_id,
            summary=f"Signal '{signal.signal_type}' ingested on {signal.resource_type}:{signal.resource_id}",
            details={"signal_id": signal.signal_id, "deduplicated": increment_count},
        )
        await self._session.flush()

    async def get_incident(self, *, tenant_id: str, incident_id: str) -> Incident:
        stmt = select(IncidentModel).where(
            IncidentModel.tenant_id == tenant_id,
            IncidentModel.incident_id == incident_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise IncidentNotFoundError(incident_id)
        return _to_incident(row)

    async def get_incident_model(self, *, tenant_id: str, incident_id: str) -> IncidentModel:
        stmt = select(IncidentModel).where(
            IncidentModel.tenant_id == tenant_id,
            IncidentModel.incident_id == incident_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise IncidentNotFoundError(incident_id)
        return row

    async def list_incidents(
        self,
        *,
        tenant_id: str,
        status: str | None = None,
        severity: str | None = None,
    ) -> list[Incident]:
        stmt = select(IncidentModel).where(IncidentModel.tenant_id == tenant_id)
        if status:
            stmt = stmt.where(IncidentModel.status == status)
        if severity:
            stmt = stmt.where(IncidentModel.severity == severity)
        stmt = stmt.order_by(IncidentModel.created_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_incident(r) for r in rows]

    async def assign_owner(
        self, *, tenant_id: str, incident_id: str, owner_id: str, actor_id: str
    ) -> Incident:
        row = await self.get_incident_model(tenant_id=tenant_id, incident_id=incident_id)
        row.owner_id = owner_id
        if row.status == "open":
            row.status = "investigating"
        row.version += 1
        row.updated_at = datetime.now(UTC)
        await self.append_event(
            tenant_id=tenant_id,
            incident_id=incident_id,
            event_type="owner_assigned",
            actor_id=actor_id,
            summary=f"Incident assigned to {owner_id}",
            details={"owner_id": owner_id},
        )
        await self._session.flush()
        return _to_incident(row)

    async def transition_status(
        self,
        *,
        tenant_id: str,
        incident_id: str,
        target_status: IncidentStatus,
        actor_id: str,
        reason: str,
    ) -> Incident:
        row = await self.get_incident_model(tenant_id=tenant_id, incident_id=incident_id)
        validate_incident_transition(row.status, target_status)  # type: ignore[arg-type]
        if target_status in {"resolved", "closed"}:
            verif_stmt = select(IncidentVerificationModel).where(
                IncidentVerificationModel.tenant_id == tenant_id,
                IncidentVerificationModel.incident_id == incident_id,
                IncidentVerificationModel.passed.is_(True),
            )
            passed_verif = (await self._session.execute(verif_stmt)).scalar_one_or_none()
            if passed_verif is None:
                raise IncidentVerificationRequiredError(incident_id)

        prev = row.status
        row.status = target_status
        row.version += 1
        row.updated_at = datetime.now(UTC)
        await self.append_event(
            tenant_id=tenant_id,
            incident_id=incident_id,
            event_type="status_changed",
            actor_id=actor_id,
            summary=f"Transitioned {prev} -> {target_status}: {reason}",
            details={"from": prev, "to": target_status},
        )
        await self._session.flush()
        return _to_incident(row)

    async def record_verification(
        self,
        *,
        tenant_id: str,
        incident_id: str,
        verified_by: str,
        passed: bool,
        evidence_summary: str,
        checks: dict[str, Any] | None = None,
    ) -> IncidentVerification:
        await self.get_incident(tenant_id=tenant_id, incident_id=incident_id)
        row = IncidentVerificationModel(
            verification_id=f"incver_{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            incident_id=incident_id,
            verified_by=verified_by,
            passed=passed,
            evidence_summary=evidence_summary,
            checks=checks or {},
            created_at=datetime.now(UTC),
        )
        self._session.add(row)
        await self.append_event(
            tenant_id=tenant_id,
            incident_id=incident_id,
            event_type="recovery_verified" if passed else "recovery_verification_failed",
            actor_id=verified_by,
            summary=evidence_summary,
            details={"passed": passed},
        )
        await self._session.flush()
        return _to_verification(row)

    async def record_postmortem(
        self,
        *,
        tenant_id: str,
        incident_id: str,
        root_cause: str,
        impact_summary: str,
        corrective_actions: list[str],
        lessons_learned: str,
        author_id: str,
    ) -> IncidentPostmortem:
        await self.get_incident(tenant_id=tenant_id, incident_id=incident_id)
        row = IncidentPostmortemModel(
            postmortem_id=f"incpm_{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            incident_id=incident_id,
            root_cause=root_cause,
            impact_summary=impact_summary,
            corrective_actions=corrective_actions,
            lessons_learned=lessons_learned,
            author_id=author_id,
            created_at=datetime.now(UTC),
        )
        self._session.add(row)
        await self.append_event(
            tenant_id=tenant_id,
            incident_id=incident_id,
            event_type="postmortem_recorded",
            actor_id=author_id,
            summary=f"Postmortem recorded: {root_cause}",
            details={"corrective_actions_count": len(corrective_actions)},
        )
        await self._session.flush()
        return _to_postmortem(row)

    async def list_timeline(self, *, tenant_id: str, incident_id: str) -> list[IncidentEvent]:
        await self.get_incident(tenant_id=tenant_id, incident_id=incident_id)
        stmt = (
            select(IncidentEventModel)
            .where(
                IncidentEventModel.tenant_id == tenant_id,
                IncidentEventModel.incident_id == incident_id,
            )
            .order_by(IncidentEventModel.created_at.asc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_event(r) for r in rows]

    async def list_resource_links(
        self, *, tenant_id: str, incident_id: str
    ) -> list[IncidentResourceLink]:
        stmt = select(IncidentResourceLinkModel).where(
            IncidentResourceLinkModel.tenant_id == tenant_id,
            IncidentResourceLinkModel.incident_id == incident_id,
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_link(r) for r in rows]

    async def list_verifications(
        self, *, tenant_id: str, incident_id: str
    ) -> list[IncidentVerification]:
        stmt = select(IncidentVerificationModel).where(
            IncidentVerificationModel.tenant_id == tenant_id,
            IncidentVerificationModel.incident_id == incident_id,
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_verification(r) for r in rows]

    async def get_postmortem(
        self, *, tenant_id: str, incident_id: str
    ) -> IncidentPostmortem | None:
        stmt = (
            select(IncidentPostmortemModel)
            .where(
                IncidentPostmortemModel.tenant_id == tenant_id,
                IncidentPostmortemModel.incident_id == incident_id,
            )
            .order_by(IncidentPostmortemModel.created_at.desc())
            .limit(1)
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return _to_postmortem(row) if row else None
