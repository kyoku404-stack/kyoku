"""Traceable governance summary report generation."""

from __future__ import annotations

import uuid
from dataclasses import asdict
from datetime import UTC, datetime

from backend.app.agents.compliance.contracts import EvidenceReference, GovernanceReport
from backend.app.agents.governance.contracts import (
    GovernanceAssessment,
    GovernanceDecision,
    GovernanceRequirement,
    GovernanceTarget,
)
from backend.app.agents.risk.contracts import RiskRecord


def generate_governance_report(
    *,
    target: GovernanceTarget,
    requirements: list[GovernanceRequirement],
    assessment: GovernanceAssessment | None,
    evidence: list[EvidenceReference],
    risks: list[RiskRecord],
    decisions: list[GovernanceDecision],
) -> GovernanceReport:
    """Assemble a traceable governance report with versions, references & unresolved gaps."""
    req_version = assessment.requirement_version if assessment else max(
        (r.version for r in requirements), default=1
    )
    unresolved_gaps = (
        [asdict(f) for f in assessment.findings if f.status != "resolved"]
        if assessment
        else []
    )
    return GovernanceReport(
        report_id=f"gov_rpt_{uuid.uuid4().hex[:12]}",
        tenant_id=target.tenant_id,
        target_id=target.target_id,
        target_name=target.name,
        target_type=target.target_type,
        activation_status=target.activation_status,
        generated_at=datetime.now(UTC).isoformat(),
        requirement_version=req_version,
        applicable_requirements=[asdict(r) for r in requirements],
        evidence_references=[asdict(e) for e in evidence],
        risks=[asdict(r) for r in risks],
        decisions=[asdict(d) for d in decisions],
        unresolved_gaps=unresolved_gaps,
    )
