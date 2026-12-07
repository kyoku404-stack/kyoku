"""Core Containment & Recovery data contracts for Phase 4.17."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

ActionCategory = Literal["containment", "recovery"]
ActionStatus = Literal["pending", "succeeded", "failed", "blocked_approval"]


@dataclass(frozen=True)
class ResponseAction:
    """Allowlisted containment or recovery action linked to an incident."""

    action_id: str
    incident_id: str
    action_type: str
    target_type: str
    target_id: str
    status: str
    requested_by: str
    idempotency_key: str
    tenant_id: str = ""
    approval_id: str | None = None
    details: dict[str, Any] = field(default_factory=dict)
    created_at: str | None = None


@dataclass(frozen=True)
class ResponseActionAttempt:
    """Recorded execution attempt for a ResponseAction."""

    attempt_id: str
    tenant_id: str
    action_id: str
    attempt_number: int
    status: str
    outcome: dict[str, Any] = field(default_factory=dict)
    error_message: str | None = None
    created_at: str | None = None


@dataclass(frozen=True)
class ResponseActionSpec:
    """Allowlisted handler definition in ResponseRegistry."""

    action_type: str
    category: ActionCategory
    requires_approval_when_high_impact: bool = False
    description: str = ""
