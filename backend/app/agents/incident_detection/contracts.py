"""Core Incident Detection data contracts for Phase 4.17."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

IncidentSeverity = Literal["low", "medium", "high", "critical"]


@dataclass(frozen=True)
class IncidentSignal:
    """Validated operational, security, or evaluation incident signal."""

    signal_id: str
    tenant_id: str
    source: str
    signal_type: str
    resource_type: str
    resource_id: str
    correlation_id: str | None
    occurred_at: str
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DetectionRule:
    """Configurable rule evaluating whether an IncidentSignal should open/update an incident."""

    rule_id: str
    source: str
    signal_type_pattern: str
    category: str
    default_severity: IncidentSeverity
    auto_contain_action: str | None = None
    enabled: bool = True


@dataclass(frozen=True)
class DetectionDecision:
    """Result of evaluating a signal against incident detection rules."""

    should_create_incident: bool
    category: str
    severity: IncidentSeverity
    title: str
    description: str
    recommended_containment: str | None = None
