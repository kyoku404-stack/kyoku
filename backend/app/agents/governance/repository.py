"""SQLAlchemy repository for Phase 4.16 Governance targets, assessments, decisions & audits."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.errors import (
    GovernanceAssessmentNotFoundError,
    GovernanceDecisionNotFoundError,
    GovernanceTargetNotFoundError,
)
from backend.app.agents.governance.contracts import (
    GovernanceAssessment,
    GovernanceAuditEvent,
    GovernanceDecision,
    GovernanceDecisionStatus,
    GovernanceFinding,
    GovernanceRequirement,
    GovernanceReview,
    GovernanceTarget,
    TargetActivationStatus,
)
from backend.app.models.agent_governance import (
    GovernanceAssessmentModel,
    GovernanceAuditEventModel,
    GovernanceDecisionModel,
    GovernanceFindingModel,
    GovernanceRequirementModel,
    GovernanceReviewModel,
    GovernanceTargetModel,
)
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
    return _ensure_utc(datetime.fromisoformat(value))


def _to_target(row: GovernanceTargetModel) -> GovernanceTarget:
    created = _ensure_utc(row.created_at)
    return GovernanceTarget(
        target_id=row.target_id,
        tenant_id=row.tenant_id,
        target_type=row.target_type,  # type: ignore[arg-type]
        external_ref_id=row.external_ref_id,
        name=row.name,
        purpose=row.purpose,
        owner_id=row.owner_id,
        intended_users=tuple(row.intended_users or ()),
        metadata=dict(row.metadata_json or {}),
        activation_status=row.activation_status,  # type: ignore[arg-type]
        created_at=created.isoformat() if created else None,
    )


def _to_finding(row: GovernanceFindingModel) -> GovernanceFinding:
    created = _ensure_utc(row.created_at)
    return GovernanceFinding(
        finding_id=row.finding_id,
        tenant_id=row.tenant_id,
        assessment_id=row.assessment_id,
        requirement_id=row.requirement_id,
        severity=row.severity,  # type: ignore[arg-type]
        status=row.status,  # type: ignore[arg-type]
        title=row.title,
        details=row.details,
        created_at=created.isoformat() if created else None,
    )


def _to_assessment(
    row: GovernanceAssessmentModel, findings: list[GovernanceFinding] | None = None
) -> GovernanceAssessment:
    created = _ensure_utc(row.created_at)
    return GovernanceAssessment(
        assessment_id=row.assessment_id,
        tenant_id=row.tenant_id,
        target_id=row.target_id,
        requirement_version=row.requirement_version,
        status=row.status,  # type: ignore[arg-type]
        applicable_requirement_ids=tuple(row.applicable_requirement_ids or ()),
        satisfied_requirement_ids=tuple(row.satisfied_requirement_ids or ()),
        unsatisfied_requirement_ids=tuple(row.unsatisfied_requirement_ids or ()),
        findings=tuple(findings or ()),
        summary=row.summary,
        created_at=created.isoformat() if created else None,
    )


def _to_decision(row: GovernanceDecisionModel) -> GovernanceDecision:
    created = _ensure_utc(row.created_at)
    due = _ensure_utc(row.review_due_at)
    return GovernanceDecision(
        decision_id=row.decision_id,
        tenant_id=row.tenant_id,
        target_type=row.target_type,
        target_id=row.target_id,
        status=row.status,  # type: ignore[arg-type]
        requirement_version=row.requirement_version,
        evidence_ids=tuple(row.evidence_ids or ()),
        reviewer_id=row.reviewer_id,
        rationale=row.rationale,
        conditions=tuple(row.conditions or ()),
        review_due_at=due.isoformat() if due else None,
        created_at=created.isoformat() if created else None,
    )


def _to_audit(row: GovernanceAuditEventModel) -> GovernanceAuditEvent:
    created = _ensure_utc(row.created_at)
    return GovernanceAuditEvent(
        event_id=row.event_id,
        tenant_id=row.tenant_id,
        entity_type=row.entity_type,
        entity_id=row.entity_id,
        action=row.action,
        actor_id=row.actor_id,
        details=dict(row.details or {}),
        created_at=created.isoformat() if created else None,
    )


class SqlAlchemyGovernanceRepository:
    """Tenant-isolated persistence for governance targets, assessments, decisions & audits."""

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
    ) -> GovernanceAuditEvent:
        row = GovernanceAuditEventModel(
            event_id=f"govaud_{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            actor_id=actor_id,
            details=details or {},
            created_at=datetime.now(UTC),
        )
        self._session.add(row)
        await self._session.flush()
        return _to_audit(row)

    async def register_target(
        self,
        *,
        tenant_id: str,
        target_type: str,
        external_ref_id: str,
        name: str,
        purpose: str,
        owner_id: str,
        intended_users: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        actor_id: str,
    ) -> GovernanceTarget:
        stmt = select(GovernanceTargetModel).where(
            GovernanceTargetModel.tenant_id == tenant_id,
            GovernanceTargetModel.target_type == target_type,
            GovernanceTargetModel.external_ref_id == external_ref_id,
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        now = datetime.now(UTC)
        if existing is not None:
            existing.name = name
            existing.purpose = purpose
            existing.owner_id = owner_id
            existing.intended_users = intended_users or []
            existing.metadata_json = metadata or {}
            existing.updated_at = now
            await self._session.flush()
            await self.record_audit(
                tenant_id=tenant_id,
                entity_type="target",
                entity_id=existing.target_id,
                action="target_updated",
                actor_id=actor_id,
                details={"external_ref_id": external_ref_id},
            )
            return _to_target(existing)

        target_id = f"gov_tgt_{uuid.uuid4().hex[:12]}"
        row = GovernanceTargetModel(
            target_id=target_id,
            tenant_id=tenant_id,
            target_type=target_type,
            external_ref_id=external_ref_id,
            name=name,
            purpose=purpose,
            owner_id=owner_id,
            intended_users=intended_users or [],
            metadata_json=metadata or {},
            activation_status="pending",
            created_at=now,
            updated_at=now,
        )
        self._session.add(row)
        await self._session.flush()
        await self.record_audit(
            tenant_id=tenant_id,
            entity_type="target",
            entity_id=target_id,
            action="target_registered",
            actor_id=actor_id,
            details={"target_type": target_type, "external_ref_id": external_ref_id},
        )
        return _to_target(row)

    async def get_target(self, *, tenant_id: str, target_id: str) -> GovernanceTarget:
        stmt = select(GovernanceTargetModel).where(
            GovernanceTargetModel.tenant_id == tenant_id,
            GovernanceTargetModel.target_id == target_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise GovernanceTargetNotFoundError(target_id)
        return _to_target(row)

    async def get_target_by_external_ref(
        self, *, tenant_id: str, target_type: str, external_ref_id: str
    ) -> GovernanceTarget | None:
        stmt = select(GovernanceTargetModel).where(
            GovernanceTargetModel.tenant_id == tenant_id,
            GovernanceTargetModel.target_type == target_type,
            GovernanceTargetModel.external_ref_id == external_ref_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return _to_target(row) if row else None

    async def list_targets(self, *, tenant_id: str) -> list[GovernanceTarget]:
        stmt = (
            select(GovernanceTargetModel)
            .where(GovernanceTargetModel.tenant_id == tenant_id)
            .order_by(GovernanceTargetModel.created_at.desc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_target(r) for r in rows]

    async def update_target_activation(
        self,
        *,
        tenant_id: str,
        target_id: str,
        activation_status: TargetActivationStatus,
    ) -> GovernanceTarget:
        stmt = select(GovernanceTargetModel).where(
            GovernanceTargetModel.tenant_id == tenant_id,
            GovernanceTargetModel.target_id == target_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise GovernanceTargetNotFoundError(target_id)
        row.activation_status = activation_status
        row.updated_at = datetime.now(UTC)
        await self._session.flush()
        return _to_target(row)

    async def upsert_requirement(
        self, *, tenant_id: str, requirement: GovernanceRequirement
    ) -> None:
        stmt = select(GovernanceRequirementModel).where(
            GovernanceRequirementModel.tenant_id == tenant_id,
            GovernanceRequirementModel.requirement_id == requirement.requirement_id,
            GovernanceRequirementModel.version == requirement.version,
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            return
        self._session.add(
            GovernanceRequirementModel(
                requirement_id=requirement.requirement_id,
                tenant_id=tenant_id,
                title=requirement.title,
                description=requirement.description,
                category=requirement.category,
                severity=requirement.severity,
                applicable_to=list(requirement.applicable_to),
                required_evidence_types=list(requirement.required_evidence_types),
                version=requirement.version,
                enabled=requirement.enabled,
                created_at=datetime.now(UTC),
            )
        )
        await self._session.flush()

    async def create_assessment(
        self,
        *,
        tenant_id: str,
        target_id: str,
        requirement_version: int,
        status: str,
        applicable_requirement_ids: list[str],
        satisfied_requirement_ids: list[str],
        unsatisfied_requirement_ids: list[str],
        findings: list[dict[str, str]],
        summary: str,
        actor_id: str,
    ) -> GovernanceAssessment:
        assessment_id = f"gov_asm_{uuid.uuid4().hex[:12]}"
        now = datetime.now(UTC)
        row = GovernanceAssessmentModel(
            assessment_id=assessment_id,
            tenant_id=tenant_id,
            target_id=target_id,
            requirement_version=requirement_version,
            status=status,
            applicable_requirement_ids=applicable_requirement_ids,
            satisfied_requirement_ids=satisfied_requirement_ids,
            unsatisfied_requirement_ids=unsatisfied_requirement_ids,
            summary=summary,
            created_at=now,
        )
        self._session.add(row)
        finding_objs: list[GovernanceFinding] = []
        for item in findings:
            f_row = GovernanceFindingModel(
                finding_id=f"gov_fnd_{uuid.uuid4().hex[:12]}",
                tenant_id=tenant_id,
                assessment_id=assessment_id,
                requirement_id=item["requirement_id"],
                severity=item["severity"],
                status=item["status"],
                title=item["title"],
                details=item["details"],
                created_at=now,
            )
            self._session.add(f_row)
            finding_objs.append(_to_finding(f_row))

        await self._session.flush()
        await self.record_audit(
            tenant_id=tenant_id,
            entity_type="assessment",
            entity_id=assessment_id,
            action="assessment_created",
            actor_id=actor_id,
            details={"target_id": target_id, "status": status},
        )
        return _to_assessment(row, finding_objs)

    async def get_assessment(
        self, *, tenant_id: str, assessment_id: str
    ) -> GovernanceAssessment:
        stmt = select(GovernanceAssessmentModel).where(
            GovernanceAssessmentModel.tenant_id == tenant_id,
            GovernanceAssessmentModel.assessment_id == assessment_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise GovernanceAssessmentNotFoundError(assessment_id)
        f_stmt = select(GovernanceFindingModel).where(
            GovernanceFindingModel.tenant_id == tenant_id,
            GovernanceFindingModel.assessment_id == assessment_id,
        )
        f_rows = (await self._session.execute(f_stmt)).scalars().all()
        return _to_assessment(row, [_to_finding(f) for f in f_rows])

    async def get_latest_assessment_for_target(
        self, *, tenant_id: str, target_id: str
    ) -> GovernanceAssessment | None:
        stmt = (
            select(GovernanceAssessmentModel)
            .where(
                GovernanceAssessmentModel.tenant_id == tenant_id,
                GovernanceAssessmentModel.target_id == target_id,
            )
            .order_by(GovernanceAssessmentModel.created_at.desc())
            .limit(1)
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        return await self.get_assessment(tenant_id=tenant_id, assessment_id=row.assessment_id)

    async def mark_assessments_needs_reassessment(
        self, *, tenant_id: str, target_id: str, reason: str, actor_id: str
    ) -> int:
        stmt = select(GovernanceAssessmentModel).where(
            GovernanceAssessmentModel.tenant_id == tenant_id,
            GovernanceAssessmentModel.target_id == target_id,
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        for row in rows:
            row.status = "needs_reassessment"
        await self._session.flush()
        if rows:
            await self.record_audit(
                tenant_id=tenant_id,
                entity_type="target",
                entity_id=target_id,
                action="reassessment_triggered",
                actor_id=actor_id,
                details={"reason": reason, "assessments_flagged": len(rows)},
            )
        return len(rows)

    async def record_decision(
        self,
        *,
        tenant_id: str,
        target_type: str,
        target_id: str,
        status: GovernanceDecisionStatus,
        requirement_version: int,
        evidence_ids: list[str],
        conditions: list[str],
        reviewer_id: str,
        rationale: str,
        activation_status: TargetActivationStatus,
        review_due_at: str | None = None,
    ) -> GovernanceDecision:
        """Persist a new immutable governance decision, update target activation, and log audit."""
        decision_id = f"gov_dec_{uuid.uuid4().hex[:12]}"
        now = datetime.now(UTC)
        row = GovernanceDecisionModel(
            decision_id=decision_id,
            tenant_id=tenant_id,
            target_type=target_type,
            target_id=target_id,
            status=status,
            requirement_version=requirement_version,
            evidence_ids=evidence_ids,
            conditions=conditions,
            reviewer_id=reviewer_id,
            rationale=rationale,
            review_due_at=_parse_dt(review_due_at),
            created_at=now,
        )
        self._session.add(row)
        await self.update_target_activation(
            tenant_id=tenant_id,
            target_id=target_id,
            activation_status=activation_status,
        )
        if review_due_at:
            self._session.add(
                GovernanceReviewModel(
                    review_id=f"gov_rev_{uuid.uuid4().hex[:12]}",
                    tenant_id=tenant_id,
                    target_id=target_id,
                    reviewer_id=reviewer_id,
                    scheduled_for=_parse_dt(review_due_at) or now,
                    status="scheduled",
                    notes=f"Scheduled from decision {decision_id}",
                )
            )
        await self._session.flush()
        await self.record_audit(
            tenant_id=tenant_id,
            entity_type="decision",
            entity_id=decision_id,
            action=f"decision_{status}",
            actor_id=reviewer_id,
            details={
                "target_id": target_id,
                "requirement_version": requirement_version,
                "conditions": conditions,
            },
        )
        return _to_decision(row)

    async def get_decision(self, *, tenant_id: str, decision_id: str) -> GovernanceDecision:
        stmt = select(GovernanceDecisionModel).where(
            GovernanceDecisionModel.tenant_id == tenant_id,
            GovernanceDecisionModel.decision_id == decision_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise GovernanceDecisionNotFoundError(decision_id)
        return _to_decision(row)

    async def list_decisions(
        self, *, tenant_id: str, target_id: str | None = None
    ) -> list[GovernanceDecision]:
        stmt = select(GovernanceDecisionModel).where(GovernanceDecisionModel.tenant_id == tenant_id)
        if target_id:
            stmt = stmt.where(GovernanceDecisionModel.target_id == target_id)
        stmt = stmt.order_by(GovernanceDecisionModel.created_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_decision(r) for r in rows]

    async def get_latest_decision_for_target(
        self, *, tenant_id: str, target_id: str
    ) -> GovernanceDecision | None:
        stmt = (
            select(GovernanceDecisionModel)
            .where(
                GovernanceDecisionModel.tenant_id == tenant_id,
                GovernanceDecisionModel.target_id == target_id,
            )
            .order_by(GovernanceDecisionModel.created_at.desc())
            .limit(1)
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return _to_decision(row) if row else None

    async def list_reviews(
        self, *, tenant_id: str, target_id: str | None = None
    ) -> list[GovernanceReview]:
        stmt = select(GovernanceReviewModel).where(GovernanceReviewModel.tenant_id == tenant_id)
        if target_id:
            stmt = stmt.where(GovernanceReviewModel.target_id == target_id)
        rows = (await self._session.execute(stmt)).scalars().all()
        results: list[GovernanceReview] = []
        for row in rows:
            sched = _ensure_utc(row.scheduled_for)
            comp = _ensure_utc(row.completed_at)
            results.append(
                GovernanceReview(
                    review_id=row.review_id,
                    tenant_id=row.tenant_id,
                    target_id=row.target_id,
                    reviewer_id=row.reviewer_id,
                    scheduled_for=sched.isoformat() if sched else "",
                    completed_at=comp.isoformat() if comp else None,
                    status=row.status,  # type: ignore[arg-type]
                    notes=row.notes,
                )
            )
        return results

    async def list_audit_events(
        self, *, tenant_id: str, entity_id: str | None = None
    ) -> list[GovernanceAuditEvent]:
        stmt = select(GovernanceAuditEventModel).where(
            GovernanceAuditEventModel.tenant_id == tenant_id
        )
        if entity_id:
            stmt = stmt.where(GovernanceAuditEventModel.entity_id == entity_id)
        stmt = stmt.order_by(GovernanceAuditEventModel.created_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_to_audit(r) for r in rows]
