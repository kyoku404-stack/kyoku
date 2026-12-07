"""Governance decision engine and readiness evaluation."""

from __future__ import annotations

from collections.abc import Iterable

from backend.app.agents.errors import GovernanceDecisionBlockedError
from backend.app.agents.governance.contracts import (
    GovernanceAssessment,
    GovernanceDecision,
    GovernanceDecisionStatus,
    GovernanceRequirement,
    TargetActivationStatus,
)


class GovernanceDecisionEngine:
    """Evaluates whether a governance decision is permitted given assessment & risk state."""

    def validate_decision(
        self,
        *,
        requested_status: GovernanceDecisionStatus,
        assessment: GovernanceAssessment | None,
        applicable_requirements: Iterable[GovernanceRequirement],
        open_critical_risk_count: int = 0,
        conditions: tuple[str, ...] = (),
        rationale: str = "",
    ) -> None:
        """Enforce governance invariants before recording a decision."""
        if not rationale.strip():
            raise GovernanceDecisionBlockedError(
                "A human governance decision must include a non-empty rationale."
            )

        if requested_status == "approved":
            if assessment is None:
                raise GovernanceDecisionBlockedError(
                    "Unconditional approval requires a completed governance assessment."
                )
            mandatory_ids = {
                req.requirement_id
                for req in applicable_requirements
                if req.severity in {"high", "critical"}
            }
            satisfied = set(assessment.satisfied_requirement_ids)
            missing_mandatory = sorted(mandatory_ids - satisfied)
            if missing_mandatory:
                raise GovernanceDecisionBlockedError(
                    "Unconditional approval is blocked because mandatory requirements lack verified evidence.",
                    details={"missing_mandatory_requirements": missing_mandatory},
                )
            if open_critical_risk_count > 0:
                raise GovernanceDecisionBlockedError(
                    "Unconditional approval is blocked while critical risks remain unresolved.",
                    details={"open_critical_risk_count": open_critical_risk_count},
                )

        if requested_status == "conditionally_approved" and not conditions:
            raise GovernanceDecisionBlockedError(
                "Conditional approval must specify at least one enforceable condition."
            )

    @staticmethod
    def activation_status_for_decision(decision: GovernanceDecision) -> TargetActivationStatus:
        """Map a governance decision status to the target's operational activation status."""
        mapping: dict[GovernanceDecisionStatus, TargetActivationStatus] = {
            "pending_review": "pending",
            "approved": "active",
            "conditionally_approved": "restricted",
            "rejected": "blocked",
            "suspended": "suspended",
            "expired": "blocked",
        }
        return mapping[decision.status]
