"""Core governance data contracts for Phase 4.16."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

RequirementSeverity = Literal["low", "medium", "high", "critical"]
GovernanceDecisionStatus = Literal[
    "pending_review",
    "approved",
    "conditionally_approved",
    "rejected",
    "suspended",
    "expired",
]
TargetActivationStatus = Literal["pending", "active", "restricted", "suspended", "blocked"]
FindingStatus = Literal["open", "mitigated", "accepted", "resolved", "unknown"]


@dataclass(frozen=True)
class GovernanceRequirement:
    """Versioned organizational governance requirement."""

    requirement_id: str
    title: str
    description: str
    category: str
    severity: RequirementSeverity
    applicable_to: tuple[str, ...]
    required_evidence_types: tuple[str, ...]
    version: int
    enabled: bool = True


@dataclass(frozen=True)
class GovernanceDecision:
    """Immutable historical governance review decision."""

    decision_id: str
    tenant_id: str
    target_type: str
    target_id: str
    status: GovernanceDecisionStatus
    requirement_version: int
    evidence_ids: tuple[str, ...]
    reviewer_id: str | None
    rationale: str
    conditions: tuple[str, ...] = ()
    review_due_at: str | None = None
    created_at: str | None = None


@dataclass(frozen=True)
class GovernanceTarget:
    """Registered agent, tool, or workflow subject to organizational governance."""

    target_id: str
    tenant_id: str
    target_type: Literal["agent", "tool", "workflow"]
    external_ref_id: str
    name: str
    purpose: str
    owner_id: str
    intended_users: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)
    activation_status: TargetActivationStatus = "pending"
    created_at: str | None = None


@dataclass(frozen=True)
class GovernanceFinding:
    """Control gap, missing evidence, or policy failure surfaced by an assessment."""

    finding_id: str
    tenant_id: str
    assessment_id: str
    requirement_id: str
    severity: RequirementSeverity
    status: FindingStatus
    title: str
    details: str
    created_at: str | None = None


@dataclass(frozen=True)
class GovernanceAssessment:
    """Point-in-time governance assessment bound to requirement versions."""

    assessment_id: str
    tenant_id: str
    target_id: str
    requirement_version: int
    status: Literal["in_progress", "needs_reassessment", "ready_for_review", "completed"]
    applicable_requirement_ids: tuple[str, ...]
    satisfied_requirement_ids: tuple[str, ...] = ()
    unsatisfied_requirement_ids: tuple[str, ...] = ()
    findings: tuple[GovernanceFinding, ...] = ()
    summary: str = ""
    created_at: str | None = None


@dataclass(frozen=True)
class GovernanceReview:
    """Scheduled or completed periodic governance review."""

    review_id: str
    tenant_id: str
    target_id: str
    reviewer_id: str | None
    scheduled_for: str
    completed_at: str | None
    status: Literal["scheduled", "completed", "overdue"]
    notes: str = ""


@dataclass(frozen=True)
class GovernanceAuditEvent:
    """Append-only governance audit trail record."""

    event_id: str
    tenant_id: str
    entity_type: str
    entity_id: str
    action: str
    actor_id: str
    details: dict[str, Any] = field(default_factory=dict)
    created_at: str | None = None
