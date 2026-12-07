"""Unified Incident Management & Recovery Service for Phase 4.17."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.incident_detection.contracts import IncidentSignal
from backend.app.agents.incidents.contracts import (
    Incident,
    IncidentEvent,
    IncidentPostmortem,
    IncidentSeverity,
    IncidentVerification,
)
from backend.app.agents.incidents.deduplication import compute_dedup_fingerprint
from backend.app.agents.incidents.ownership import validate_owner_assignment
from backend.app.agents.incidents.repository import (
    SqlAlchemyIncidentRepository,
    _ensure_utc,
)
from backend.app.agents.recovery.containment import execute_containment_handler
from backend.app.agents.recovery.contracts import ResponseAction, ResponseActionAttempt
from backend.app.agents.recovery.execution_recovery import execute_recovery_handler
from backend.app.agents.recovery.policies import authorize_response_action
from backend.app.agents.recovery.recovery_planner import recommend_recovery_actions
from backend.app.agents.recovery.response_registry import ResponseRegistry
from backend.app.agents.recovery.verification import evaluate_recovery_verification
from backend.app.agents.security.context import SecurityContext
from backend.app.agents.security.policy_engine import AgentPolicyEngine
from backend.app.models.agent_incidents import (
    IncidentActionAttemptModel,
    IncidentResponseActionModel,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _to_action(row: IncidentResponseActionModel) -> ResponseAction:
    created = _ensure_utc(row.created_at)
    return ResponseAction(
        action_id=row.action_id,
        tenant_id=row.tenant_id,
        incident_id=row.incident_id,
        action_type=row.action_type,
        target_type=row.target_type,
        target_id=row.target_id,
        status=row.status,
        requested_by=row.requested_by,
        idempotency_key=row.idempotency_key,
        approval_id=row.approval_id,
        details=dict(row.details or {}),
        created_at=created.isoformat() if created else None,
    )


def _to_attempt(row: IncidentActionAttemptModel) -> ResponseActionAttempt:
    created = _ensure_utc(row.created_at)
    return ResponseActionAttempt(
        attempt_id=row.attempt_id,
        tenant_id=row.tenant_id,
        action_id=row.action_id,
        attempt_number=row.attempt_number,
        status=row.status,
        outcome=dict(row.outcome or {}),
        error_message=row.error_message,
        created_at=created.isoformat() if created else None,
    )


class IncidentManagementService:
    """Coordinates incident ingestion, deduplication, containment, recovery & postmortems."""

    def __init__(
        self,
        session: AsyncSession,
        response_registry: ResponseRegistry | None = None,
        policy_engine: AgentPolicyEngine | None = None,
    ) -> None:
        self._session = session
        self._repo = SqlAlchemyIncidentRepository(session)
        self._registry = response_registry or ResponseRegistry()
        self._policy_engine = policy_engine

    async def ingest_signal(
        self,
        *,
        signal: IncidentSignal,
        actor_id: str,
        expected_tenant_id: str,
    ) -> tuple[Incident, bool]:
        """Validate, deduplicate, and ingest an incident signal. Returns (incident, deduplicated)."""
        from backend.app.agents.incident_detection.rules import evaluate_signal
        from backend.app.agents.incident_detection.signal_ingestion import (
            validate_signal,
        )

        clean = validate_signal(signal, expected_tenant_id=expected_tenant_id)
        fp = compute_dedup_fingerprint(
            tenant_id=clean.tenant_id,
            source=clean.source,
            signal_type=clean.signal_type,
            resource_type=clean.resource_type,
            resource_id=clean.resource_id,
        )
        existing = await self._repo.find_active_by_fingerprint_or_correlation(
            tenant_id=clean.tenant_id,
            fingerprint=fp,
            correlation_id=clean.correlation_id,
        )
        if existing is not None:
            await self._repo.attach_signal(
                incident_row=existing,
                signal=clean,
                fingerprint=fp,
                actor_id=actor_id,
                increment_count=True,
            )
            updated = await self._repo.get_incident(
                tenant_id=clean.tenant_id, incident_id=existing.incident_id
            )
            return updated, True

        decision = evaluate_signal(clean)
        created = await self._repo.create_incident(
            tenant_id=clean.tenant_id,
            title=decision.title,
            description=decision.description,
            severity=decision.severity,
            category=decision.category,
            source_type=clean.source,
            source_id=clean.signal_id,
            actor_id=actor_id,
            fingerprint=fp,
            correlation_id=clean.correlation_id,
        )
        row = await self._repo.get_incident_model(
            tenant_id=clean.tenant_id, incident_id=created.incident_id
        )
        await self._repo.attach_signal(
            incident_row=row,
            signal=clean,
            fingerprint=fp,
            actor_id=actor_id,
            increment_count=False,
        )
        return created, False

    async def create_manual_incident(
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
        correlation_id: str | None = None,
    ) -> Incident:
        return await self._repo.create_incident(
            tenant_id=tenant_id,
            title=title,
            description=description,
            severity=severity,
            category=category,
            source_type=source_type,
            source_id=source_id,
            actor_id=actor_id,
            owner_id=owner_id,
            correlation_id=correlation_id,
        )

    async def list_incidents(
        self,
        *,
        tenant_id: str,
        status: str | None = None,
        severity: str | None = None,
    ) -> list[Incident]:
        return await self._repo.list_incidents(
            tenant_id=tenant_id, status=status, severity=severity
        )

    async def get_incident_details(self, *, tenant_id: str, incident_id: str) -> dict[str, Any]:
        inc = await self._repo.get_incident(tenant_id=tenant_id, incident_id=incident_id)
        links = await self._repo.list_resource_links(tenant_id=tenant_id, incident_id=incident_id)
        verifications = await self._repo.list_verifications(
            tenant_id=tenant_id, incident_id=incident_id
        )
        postmortem = await self._repo.get_postmortem(tenant_id=tenant_id, incident_id=incident_id)
        actions = await self.list_actions(tenant_id=tenant_id, incident_id=incident_id)
        return {
            "incident": inc,
            "resource_links": links,
            "verifications": verifications,
            "postmortem": postmortem,
            "actions": actions,
            "recommended_recovery_actions": recommend_recovery_actions(inc.category),
        }

    async def get_timeline(self, *, tenant_id: str, incident_id: str) -> list[IncidentEvent]:
        return await self._repo.list_timeline(tenant_id=tenant_id, incident_id=incident_id)

    async def assign_owner(
        self, *, tenant_id: str, incident_id: str, owner_id: str, actor_id: str
    ) -> Incident:
        cleaned = validate_owner_assignment(owner_id)
        return await self._repo.assign_owner(
            tenant_id=tenant_id, incident_id=incident_id, owner_id=cleaned, actor_id=actor_id
        )

    async def _find_action_by_idempotency(
        self, *, tenant_id: str, incident_id: str, idempotency_key: str
    ) -> IncidentResponseActionModel | None:
        stmt = select(IncidentResponseActionModel).where(
            IncidentResponseActionModel.tenant_id == tenant_id,
            IncidentResponseActionModel.incident_id == incident_id,
            IncidentResponseActionModel.idempotency_key == idempotency_key,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def execute_containment(
        self,
        *,
        security_context: SecurityContext,
        incident_id: str,
        action_type: str,
        target_type: str,
        target_id: str,
        idempotency_key: str,
        parameters: dict[str, Any] | None = None,
    ) -> tuple[ResponseAction, Incident]:
        tenant_id = security_context.tenant_id
        inc = await self._repo.get_incident(tenant_id=tenant_id, incident_id=incident_id)
        spec = self._registry.get_spec(action_type, expected_category="containment")
        await authorize_response_action(
            session=self._session,
            security_context=security_context,
            spec=spec,
            target_id=target_id,
            high_impact=False,
            policy_engine=self._policy_engine,
        )

        existing = await self._find_action_by_idempotency(
            tenant_id=tenant_id, incident_id=incident_id, idempotency_key=idempotency_key
        )
        if existing is not None:
            return _to_action(existing), inc

        now = datetime.now(UTC)
        action_id = f"incact_{uuid.uuid4().hex[:12]}"
        action_row = IncidentResponseActionModel(
            action_id=action_id,
            tenant_id=tenant_id,
            incident_id=incident_id,
            action_type=action_type,
            target_type=target_type,
            target_id=target_id,
            status="pending",
            requested_by=security_context.principal_id,
            idempotency_key=idempotency_key,
            details=parameters or {},
            created_at=now,
        )
        self._session.add(action_row)
        await self._session.flush()

        succeeded, outcome, err_msg = execute_containment_handler(
            action_type=action_type,
            target_type=target_type,
            target_id=target_id,
            parameters=parameters,
        )
        action_row.status = "succeeded" if succeeded else "failed"
        self._session.add(
            IncidentActionAttemptModel(
                attempt_id=f"incatt_{uuid.uuid4().hex[:12]}",
                tenant_id=tenant_id,
                action_id=action_id,
                attempt_number=1,
                status=action_row.status,
                outcome=outcome,
                error_message=err_msg,
                created_at=now,
            )
        )
        await self._repo.append_event(
            tenant_id=tenant_id,
            incident_id=incident_id,
            event_type="containment_succeeded" if succeeded else "containment_failed",
            actor_id=security_context.principal_id,
            summary=(
                f"Containment '{action_type}' succeeded on {target_type}:{target_id}"
                if succeeded
                else (err_msg or f"Containment '{action_type}' failed.")
            ),
            details={"action_id": action_id, "outcome": outcome},
        )
        await self._session.flush()

        if succeeded:
            inc = await self._repo.transition_status(
                tenant_id=tenant_id,
                incident_id=incident_id,
                target_status="contained",
                actor_id=security_context.principal_id,
                reason=f"Containment '{action_type}' applied",
            )
        return _to_action(action_row), inc

    async def execute_recovery(
        self,
        *,
        security_context: SecurityContext,
        incident_id: str,
        action_type: str,
        target_type: str,
        target_id: str,
        idempotency_key: str,
        high_impact: bool = False,
        approval_id: str | None = None,
        parameters: dict[str, Any] | None = None,
    ) -> tuple[ResponseAction, Incident]:
        tenant_id = security_context.tenant_id
        inc = await self._repo.get_incident(tenant_id=tenant_id, incident_id=incident_id)
        spec = self._registry.get_spec(action_type, expected_category="recovery")
        await authorize_response_action(
            session=self._session,
            security_context=security_context,
            spec=spec,
            target_id=target_id,
            high_impact=high_impact,
            approval_id=approval_id,
            policy_engine=self._policy_engine,
        )

        existing = await self._find_action_by_idempotency(
            tenant_id=tenant_id, incident_id=incident_id, idempotency_key=idempotency_key
        )
        if existing is not None:
            return _to_action(existing), inc

        now = datetime.now(UTC)
        action_id = f"incact_{uuid.uuid4().hex[:12]}"
        action_row = IncidentResponseActionModel(
            action_id=action_id,
            tenant_id=tenant_id,
            incident_id=incident_id,
            action_type=action_type,
            target_type=target_type,
            target_id=target_id,
            status="pending",
            requested_by=security_context.principal_id,
            idempotency_key=idempotency_key,
            approval_id=approval_id,
            details=parameters or {},
            created_at=now,
        )
        self._session.add(action_row)
        await self._session.flush()

        succeeded, outcome, err_msg = execute_recovery_handler(
            action_type=action_type,
            target_type=target_type,
            target_id=target_id,
            security_context=security_context,
            parameters=parameters,
        )
        action_row.status = "succeeded" if succeeded else "failed"
        self._session.add(
            IncidentActionAttemptModel(
                attempt_id=f"incatt_{uuid.uuid4().hex[:12]}",
                tenant_id=tenant_id,
                action_id=action_id,
                attempt_number=1,
                status=action_row.status,
                outcome=outcome,
                error_message=err_msg,
                created_at=now,
            )
        )
        await self._repo.append_event(
            tenant_id=tenant_id,
            incident_id=incident_id,
            event_type="recovery_succeeded" if succeeded else "recovery_failed",
            actor_id=security_context.principal_id,
            summary=(
                f"Recovery '{action_type}' succeeded on {target_type}:{target_id}"
                if succeeded
                else (err_msg or f"Recovery '{action_type}' failed.")
            ),
            details={"action_id": action_id, "outcome": outcome},
        )
        await self._session.flush()

        if succeeded and inc.status in {"open", "investigating", "contained"}:
            inc = await self._repo.transition_status(
                tenant_id=tenant_id,
                incident_id=incident_id,
                target_status="recovering",
                actor_id=security_context.principal_id,
                reason=f"Recovery '{action_type}' executed",
            )
        return _to_action(action_row), inc

    async def list_actions(self, *, tenant_id: str, incident_id: str) -> list[dict[str, Any]]:
        await self._repo.get_incident(tenant_id=tenant_id, incident_id=incident_id)
        stmt = (
            select(IncidentResponseActionModel)
            .where(
                IncidentResponseActionModel.tenant_id == tenant_id,
                IncidentResponseActionModel.incident_id == incident_id,
            )
            .order_by(IncidentResponseActionModel.created_at.asc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        results: list[dict[str, Any]] = []
        for row in rows:
            att_stmt = select(IncidentActionAttemptModel).where(
                IncidentActionAttemptModel.tenant_id == tenant_id,
                IncidentActionAttemptModel.action_id == row.action_id,
            )
            attempts = (await self._session.execute(att_stmt)).scalars().all()
            results.append(
                {
                    "action": _to_action(row),
                    "attempts": [_to_attempt(a) for a in attempts],
                }
            )
        return results

    async def resolve_incident(
        self,
        *,
        tenant_id: str,
        incident_id: str,
        verified_by: str,
        evidence_summary: str,
        checks: dict[str, Any] | None = None,
        passed: bool = True,
    ) -> tuple[Incident, IncidentVerification]:
        verif_passed, msg = evaluate_recovery_verification(checks=checks, passed=passed)
        verification = await self._repo.record_verification(
            tenant_id=tenant_id,
            incident_id=incident_id,
            verified_by=verified_by,
            passed=verif_passed,
            evidence_summary=f"{evidence_summary} ({msg})",
            checks=checks,
        )
        if verif_passed:
            inc = await self._repo.transition_status(
                tenant_id=tenant_id,
                incident_id=incident_id,
                target_status="resolved",
                actor_id=verified_by,
                reason=evidence_summary,
            )
            return inc, verification
        # Failed verification does not resolve; returns current incident
        inc = await self._repo.get_incident(tenant_id=tenant_id, incident_id=incident_id)
        return inc, verification

    async def move_to_monitoring(
        self, *, tenant_id: str, incident_id: str, actor_id: str, reason: str
    ) -> Incident:
        return await self._repo.transition_status(
            tenant_id=tenant_id,
            incident_id=incident_id,
            target_status="monitoring",
            actor_id=actor_id,
            reason=reason,
        )

    async def close_incident(
        self,
        *,
        tenant_id: str,
        incident_id: str,
        author_id: str,
        root_cause: str,
        impact_summary: str,
        corrective_actions: list[str],
        lessons_learned: str = "",
    ) -> tuple[Incident, IncidentPostmortem]:
        postmortem = await self._repo.record_postmortem(
            tenant_id=tenant_id,
            incident_id=incident_id,
            root_cause=root_cause,
            impact_summary=impact_summary,
            corrective_actions=corrective_actions,
            lessons_learned=lessons_learned,
            author_id=author_id,
        )
        inc = await self._repo.transition_status(
            tenant_id=tenant_id,
            incident_id=incident_id,
            target_status="closed",
            actor_id=author_id,
            reason="Postmortem recorded and incident closed",
        )
        return inc, postmortem
