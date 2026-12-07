"""Core Risk Register data contracts for Phase 4.16."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

RiskStatus = Literal["identified", "assessed", "mitigating", "accepted", "resolved"]
RiskSeverity = Literal["low", "moderate", "high", "critical"]


@dataclass(frozen=True)
class RiskAcceptance:
    """Formal risk acceptance metadata (distinct from risk resolution)."""

    accepted_by: str
    accepted_at: str
    expires_at: str | None
    conditions: str


@dataclass(frozen=True)
class RiskRecord:
    """AI risk record associated with an agent, tool, or workflow."""

    risk_id: str
    tenant_id: str
    target_type: str
    target_id: str
    title: str
    description: str
    likelihood: int  # 1-5
    impact: int  # 1-5
    owner_id: str | None
    status: RiskStatus
    inherent_score: int = 0
    residual_score: int = 0
    severity: RiskSeverity = "low"
    review_due_at: str | None = None
    acceptance: RiskAcceptance | None = None
    created_at: str | None = None
    updated_at: str | None = None


@dataclass(frozen=True)
class RiskMitigation:
    """Remediation plan attached to a risk record."""

    mitigation_id: str
    tenant_id: str
    risk_id: str
    action_plan: str
    owner_id: str | None
    due_date: str | None
    status: Literal["planned", "in_progress", "completed", "cancelled"] = "planned"
    completed_at: str | None = None
    created_at: str | None = None
