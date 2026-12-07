"""Core Compliance Evidence & Reporting data contracts for Phase 4.16."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

EvidenceStatus = Literal["pending_verification", "verified", "stale", "rejected"]
AuthoritativeSourceType = Literal[
    "evaluation",
    "security_policy",
    "security_audit",
    "approval",
    "observability",
    "research",
]


@dataclass(frozen=True)
class EvidenceReference:
    """Reference pointer to an existing KEEP record (never duplicates sensitive payloads)."""

    evidence_id: str
    tenant_id: str
    source_type: str
    source_record_id: str
    requirement_id: str
    source_version: str | None
    status: EvidenceStatus
    collected_at: str
    target_id: str = ""
    expires_at: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EvidenceValidationResult:
    """Result of validating an evidence reference against tenant, authority & freshness rules."""

    valid: bool
    status: EvidenceStatus
    reason: str
    stale: bool = False


@dataclass(frozen=True)
class GovernanceReport:
    """Traceable internal governance summary report (not an official certification)."""

    report_id: str
    tenant_id: str
    target_id: str
    target_name: str
    target_type: str
    activation_status: str
    generated_at: str
    requirement_version: int
    applicable_requirements: list[dict[str, Any]]
    evidence_references: list[dict[str, Any]]
    risks: list[dict[str, Any]]
    decisions: list[dict[str, Any]]
    unresolved_gaps: list[dict[str, Any]]
    disclaimer: str = (
        "Internal KEEP governance summary report generated from traceable platform records; "
        "not an official external compliance certification."
    )
