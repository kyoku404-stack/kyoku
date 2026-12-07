"""Core Incident Management data contracts for Phase 4.17."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

IncidentSeverity = Literal["low", "medium", "high", "critical"]
IncidentStatus = Literal[
    "open",
    "investigating",
    "contained",
    "recovering",
    "monitoring",
    "resolved",
    "closed",
]


@dataclass(frozen=True)
class Incident:
    """Core incident record coordinating detection, containment, and recovery."""

    incident_id: str
    tenant_id: str
    title: str
    description: str
    severity: IncidentSeverity
    status: IncidentStatus
    source_type: str
    source_id: str
    owner_id: str | None
    category: str = "operational"
    fingerprint: str = ""
    correlation_id: str | None = None
    version: int = 1
    signal_count: int = 1
    created_at: str | None = None
    updated_at: str | None = None


@dataclass(frozen=True)
class IncidentEvent:
    """Append-oriented chronological incident timeline entry."""

    event_id: str
    tenant_id: str
    incident_id: str
    event_type: str
    actor_id: str
    summary: str
    details: dict[str, Any] = field(default_factory=dict)
    created_at: str | None = None


@dataclass(frozen=True)
class IncidentResourceLink:
    """Link associating an incident with an affected execution, agent, tool, or dependency."""

    link_id: str
    tenant_id: str
    incident_id: str
    resource_type: str
    resource_id: str
    impact_level: str = "affected"
    created_at: str | None = None


@dataclass(frozen=True)
class IncidentVerification:
    """Recorded verification proving recovery succeeded before resolution."""

    verification_id: str
    tenant_id: str
    incident_id: str
    verified_by: str
    passed: bool
    evidence_summary: str
    checks: dict[str, Any] = field(default_factory=dict)
    created_at: str | None = None


@dataclass(frozen=True)
class IncidentPostmortem:
    """Post-incident review capturing root cause, impact, and corrective actions."""

    postmortem_id: str
    tenant_id: str
    incident_id: str
    root_cause: str
    impact_summary: str
    corrective_actions: tuple[str, ...]
    lessons_learned: str
    author_id: str
    created_at: str | None = None
