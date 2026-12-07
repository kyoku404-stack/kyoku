"""Unified Governance, Compliance & Risk Service for Phase 4.16."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.compliance.contracts import EvidenceReference, GovernanceReport
from backend.app.agents.compliance.evidence_collector import verify_source_record_tenant
from backend.app.agents.compliance.evidence_registry import SqlAlchemyEvidenceRepository
from backend.app.agents.compliance.evidence_validation import (
    validate_evidence_reference,
)
from backend.app.agents.compliance.reporting import generate_governance_report
from backend.app.agents.compliance.requirement_mapping import (
    map_evidence_to_requirements,
)
from backend.app.agents.errors import (
    GovernanceDecisionBlockedError,
    GovernanceEvidenceInvalidError,
)
from backend.app.agents.governance.applicability import (
    calculate_applicable_requirements,
)
from backend.app.agents.governance.contracts import (
    GovernanceAssessment,
    GovernanceDecision,
    GovernanceDecisionStatus,
    GovernanceRequirement,
    GovernanceTarget,
)
from backend.app.agents.governance.decision_engine import GovernanceDecisionEngine
from backend.app.agents.governance.enforcement import GovernanceActivationGuard
from backend.app.agents.governance.policy_registry import GovernancePolicyRegistry
from backend.app.agents.governance.repository import SqlAlchemyGovernanceRepository
from backend.app.agents.risk.contracts import (
    RiskAcceptance,
    RiskMitigation,
    RiskRecord,
    RiskStatus,
)
from backend.app.agents.risk.repository import SqlAlchemyRiskRepository
from backend.app.agents.risk.risk_registry import count_unresolved_critical_risks
from sqlalchemy.ext.asyncio import AsyncSession


class GovernanceService:
    """Orchestrates governance targets, assessments, evidence, risks, decisions, and reports."""

    def __init__(
        self,
        session: AsyncSession,
        policy_registry: GovernancePolicyRegistry | None = None,
    ) -> None:
        self._session = session
        self._gov_repo = SqlAlchemyGovernanceRepository(session)
        self._risk_repo = SqlAlchemyRiskRepository(session)
        self._ev_repo = SqlAlchemyEvidenceRepository(session)
        self._registry = policy_registry or GovernancePolicyRegistry()
        self._decision_engine = GovernanceDecisionEngine()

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
        return await self._gov_repo.register_target(
            tenant_id=tenant_id,
            target_type=target_type,
            external_ref_id=external_ref_id,
            name=name,
            purpose=purpose,
            owner_id=owner_id,
            intended_users=intended_users,
            metadata=metadata,
            actor_id=actor_id,
        )

    async def list_targets(self, *, tenant_id: str) -> list[GovernanceTarget]:
        return await self._gov_repo.list_targets(tenant_id=tenant_id)

    async def get_target_profile(self, *, tenant_id: str, target_id: str) -> dict[str, Any]:
        target = await self._gov_repo.get_target(tenant_id=tenant_id, target_id=target_id)
        applicable = calculate_applicable_requirements(target, self._registry.list_current())
        latest_assessment = await self._gov_repo.get_latest_assessment_for_target(
            tenant_id=tenant_id, target_id=target_id
        )
        latest_decision = await self._gov_repo.get_latest_decision_for_target(
            tenant_id=tenant_id, target_id=target_id
        )
        risks = await self._risk_repo.list_risks(tenant_id=tenant_id, target_id=target_id)
        evidence = await self._ev_repo.list_evidence(tenant_id=tenant_id, target_id=target_id)
        return {
            "target": target,
            "applicable_requirements": applicable,
            "latest_assessment": latest_assessment,
            "latest_decision": latest_decision,
            "risks": risks,
            "evidence": evidence,
        }

    def list_requirements(
        self, *, target: GovernanceTarget | None = None
    ) -> list[GovernanceRequirement]:
        reqs = self._registry.list_current()
        if target is not None:
            return calculate_applicable_requirements(target, reqs)
        return reqs

    async def run_assessment(
        self, *, tenant_id: str, target_id: str, actor_id: str
    ) -> GovernanceAssessment:
        target = await self._gov_repo.get_target(tenant_id=tenant_id, target_id=target_id)
        applicable = calculate_applicable_requirements(target, self._registry.list_current())
        for req in applicable:
            await self._gov_repo.upsert_requirement(tenant_id=tenant_id, requirement=req)

        evidence_items = await self._ev_repo.list_evidence(
            tenant_id=tenant_id, target_id=target_id
        )
        satisfied, unsatisfied, findings = map_evidence_to_requirements(applicable, evidence_items)
        status = "ready_for_review" if not unsatisfied else "in_progress"
        summary = (
            f"Assessed {len(applicable)} applicable requirements: "
            f"{len(satisfied)} satisfied, {len(unsatisfied)} unsatisfied."
        )
        return await self._gov_repo.create_assessment(
            tenant_id=tenant_id,
            target_id=target_id,
            requirement_version=self._registry.current_catalog_version(),
            status=status,
            applicable_requirement_ids=[r.requirement_id for r in applicable],
            satisfied_requirement_ids=satisfied,
            unsatisfied_requirement_ids=unsatisfied,
            findings=findings,
            summary=summary,
            actor_id=actor_id,
        )

    async def get_assessment(
        self, *, tenant_id: str, assessment_id: str
    ) -> GovernanceAssessment:
        return await self._gov_repo.get_assessment(
            tenant_id=tenant_id, assessment_id=assessment_id
        )

    async def attach_evidence(
        self,
        *,
        tenant_id: str,
        target_id: str,
        source_type: str,
        source_record_id: str,
        requirement_id: str,
        source_version: str | None = None,
        collected_at: datetime | None = None,
        expires_at: datetime | None = None,
        metadata: dict[str, Any] | None = None,
        actor_id: str,
    ) -> EvidenceReference:
        await self._gov_repo.get_target(tenant_id=tenant_id, target_id=target_id)
        source_tenant = await verify_source_record_tenant(
            self._session,
            source_type=source_type,
            source_record_id=source_record_id,
            expected_tenant_id=tenant_id,
        )
        collected_dt = collected_at or datetime.now(UTC)
        candidate = EvidenceReference(
            evidence_id=f"ev_chk_{uuid.uuid4().hex[:8]}",
            tenant_id=tenant_id,
            target_id=target_id,
            source_type=source_type,
            source_record_id=source_record_id,
            requirement_id=requirement_id,
            source_version=source_version,
            status="pending_verification",
            collected_at=collected_dt.isoformat(),
            expires_at=expires_at.isoformat() if expires_at else None,
        )
        validation = validate_evidence_reference(
            candidate,
            expected_tenant_id=tenant_id,
            source_tenant_id=source_tenant,
        )
        if validation.status == "rejected":
            raise GovernanceEvidenceInvalidError(validation.reason)

        stored = await self._ev_repo.attach_evidence(
            tenant_id=tenant_id,
            target_id=target_id,
            source_type=source_type,
            source_record_id=source_record_id,
            requirement_id=requirement_id,
            source_version=source_version,
            status=validation.status,
            collected_at=collected_dt,
            expires_at=expires_at,
            metadata=metadata,
        )
        await self._gov_repo.record_audit(
            tenant_id=tenant_id,
            entity_type="evidence",
            entity_id=stored.evidence_id,
            action=f"evidence_{stored.status}",
            actor_id=actor_id,
            details={"target_id": target_id, "requirement_id": requirement_id},
        )
        if stored.status == "stale":
            await self._gov_repo.mark_assessments_needs_reassessment(
                tenant_id=tenant_id,
                target_id=target_id,
                reason=f"Stale evidence {stored.evidence_id} attached",
                actor_id=actor_id,
            )
        return stored

    async def mark_evidence_stale(
        self, *, tenant_id: str, evidence_id: str, actor_id: str
    ) -> EvidenceReference:
        updated = await self._ev_repo.update_status(
            tenant_id=tenant_id, evidence_id=evidence_id, status="stale"
        )
        await self._gov_repo.mark_assessments_needs_reassessment(
            tenant_id=tenant_id,
            target_id=updated.target_id,
            reason=f"Evidence {evidence_id} marked stale",
            actor_id=actor_id,
        )
        return updated

    async def list_evidence(
        self,
        *,
        tenant_id: str,
        target_id: str | None = None,
        requirement_id: str | None = None,
        status: str | None = None,
    ) -> list[EvidenceReference]:
        return await self._ev_repo.list_evidence(
            tenant_id=tenant_id,
            target_id=target_id,
            requirement_id=requirement_id,
            status=status,
        )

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
        actor_id: str,
    ) -> RiskRecord:
        risk = await self._risk_repo.create_risk(
            tenant_id=tenant_id,
            target_type=target_type,
            target_id=target_id,
            title=title,
            description=description,
            likelihood=likelihood,
            impact=impact,
            owner_id=owner_id,
            status=status,
            review_due_at=review_due_at,
        )
        await self._gov_repo.record_audit(
            tenant_id=tenant_id,
            entity_type="risk",
            entity_id=risk.risk_id,
            action="risk_created",
            actor_id=actor_id,
            details={"severity": risk.severity, "inherent_score": risk.inherent_score},
        )
        return risk

    async def update_risk(
        self,
        *,
        tenant_id: str,
        risk_id: str,
        actor_id: str,
        likelihood: int | None = None,
        impact: int | None = None,
        residual_score: int | None = None,
        owner_id: str | None = None,
        status: RiskStatus | None = None,
        review_due_at: str | None = None,
        acceptance: RiskAcceptance | None = None,
        mitigation_plan: str | None = None,
        mitigation_due_date: str | None = None,
    ) -> tuple[RiskRecord, RiskMitigation | None]:
        risk = await self._risk_repo.update_risk(
            tenant_id=tenant_id,
            risk_id=risk_id,
            likelihood=likelihood,
            impact=impact,
            residual_score=residual_score,
            owner_id=owner_id,
            status=status,
            review_due_at=review_due_at,
            acceptance=acceptance,
        )
        mitigation: RiskMitigation | None = None
        if mitigation_plan:
            mitigation = await self._risk_repo.add_mitigation(
                tenant_id=tenant_id,
                risk_id=risk_id,
                action_plan=mitigation_plan,
                owner_id=owner_id or risk.owner_id,
                due_date=mitigation_due_date,
            )
        await self._gov_repo.record_audit(
            tenant_id=tenant_id,
            entity_type="risk",
            entity_id=risk_id,
            action="risk_updated",
            actor_id=actor_id,
            details={"status": risk.status, "residual_score": risk.residual_score},
        )
        return risk, mitigation

    async def list_risks(
        self,
        *,
        tenant_id: str,
        target_id: str | None = None,
        status: str | None = None,
        severity: str | None = None,
    ) -> list[RiskRecord]:
        return await self._risk_repo.list_risks(
            tenant_id=tenant_id,
            target_id=target_id,
            status=status,
            severity=severity,
        )

    async def record_decision(
        self,
        *,
        tenant_id: str,
        target_id: str,
        status: GovernanceDecisionStatus,
        reviewer_id: str,
        rationale: str,
        conditions: list[str] | None = None,
        review_due_at: str | None = None,
    ) -> GovernanceDecision:
        target = await self._gov_repo.get_target(tenant_id=tenant_id, target_id=target_id)
        applicable = calculate_applicable_requirements(target, self._registry.list_current())
        assessment = await self._gov_repo.get_latest_assessment_for_target(
            tenant_id=tenant_id, target_id=target_id
        )
        risks = await self._risk_repo.list_risks(tenant_id=tenant_id, target_id=target_id)
        evidence_items = await self._ev_repo.list_evidence(
            tenant_id=tenant_id, target_id=target_id
        )
        verified_ev_ids = [ev.evidence_id for ev in evidence_items if ev.status == "verified"]

        self._decision_engine.validate_decision(
            requested_status=status,
            assessment=assessment,
            applicable_requirements=applicable,
            open_critical_risk_count=count_unresolved_critical_risks(risks),
            conditions=tuple(conditions or ()),
            rationale=rationale,
        )

        req_version = (
            assessment.requirement_version
            if assessment
            else self._registry.current_catalog_version()
        )
        dummy_decision = GovernanceDecision(
            decision_id="pending",
            tenant_id=tenant_id,
            target_type=target.target_type,
            target_id=target_id,
            status=status,
            requirement_version=req_version,
            evidence_ids=tuple(verified_ev_ids),
            reviewer_id=reviewer_id,
            rationale=rationale,
            conditions=tuple(conditions or ()),
        )
        activation_status = self._decision_engine.activation_status_for_decision(dummy_decision)
        return await self._gov_repo.record_decision(
            tenant_id=tenant_id,
            target_type=target.target_type,
            target_id=target_id,
            status=status,
            requirement_version=req_version,
            evidence_ids=verified_ev_ids,
            conditions=conditions or [],
            reviewer_id=reviewer_id,
            rationale=rationale,
            activation_status=activation_status,
            review_due_at=review_due_at,
        )

    async def suspend_decision(
        self,
        *,
        tenant_id: str,
        decision_id: str,
        reviewer_id: str,
        rationale: str,
    ) -> GovernanceDecision:
        if not rationale.strip():
            raise GovernanceDecisionBlockedError(
                "Suspending a governance decision requires a non-empty rationale."
            )
        existing = await self._gov_repo.get_decision(
            tenant_id=tenant_id, decision_id=decision_id
        )
        return await self._gov_repo.record_decision(
            tenant_id=tenant_id,
            target_type=existing.target_type,
            target_id=existing.target_id,
            status="suspended",
            requirement_version=existing.requirement_version,
            evidence_ids=list(existing.evidence_ids),
            conditions=list(existing.conditions),
            reviewer_id=reviewer_id,
            rationale=rationale,
            activation_status="suspended",
        )

    async def list_decisions(
        self, *, tenant_id: str, target_id: str | None = None
    ) -> list[GovernanceDecision]:
        return await self._gov_repo.list_decisions(tenant_id=tenant_id, target_id=target_id)

    async def verify_activation(
        self,
        *,
        tenant_id: str,
        target_id: str,
        operation_context: dict[str, Any] | None = None,
    ) -> GovernanceTarget:
        target = await self._gov_repo.get_target(tenant_id=tenant_id, target_id=target_id)
        latest_decision = await self._gov_repo.get_latest_decision_for_target(
            tenant_id=tenant_id, target_id=target_id
        )
        GovernanceActivationGuard.check_activation(
            target=target,
            latest_decision=latest_decision,
            operation_context=operation_context,
        )
        return target

    async def generate_report(
        self, *, tenant_id: str, target_id: str, actor_id: str
    ) -> GovernanceReport:
        target = await self._gov_repo.get_target(tenant_id=tenant_id, target_id=target_id)
        applicable = calculate_applicable_requirements(target, self._registry.list_current())
        assessment = await self._gov_repo.get_latest_assessment_for_target(
            tenant_id=tenant_id, target_id=target_id
        )
        evidence = await self._ev_repo.list_evidence(tenant_id=tenant_id, target_id=target_id)
        risks = await self._risk_repo.list_risks(tenant_id=tenant_id, target_id=target_id)
        decisions = await self._gov_repo.list_decisions(
            tenant_id=tenant_id, target_id=target_id
        )
        report = generate_governance_report(
            target=target,
            requirements=applicable,
            assessment=assessment,
            evidence=evidence,
            risks=risks,
            decisions=decisions,
        )
        await self._gov_repo.record_audit(
            tenant_id=tenant_id,
            entity_type="report",
            entity_id=report.report_id,
            action="report_generated",
            actor_id=actor_id,
            details={"target_id": target_id, "requirement_version": report.requirement_version},
        )
        return report
