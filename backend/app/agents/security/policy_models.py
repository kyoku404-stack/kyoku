"""KEEP Phase 4.15 — Policy Request, Decision, Audit & Alert Contracts."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_policy_id() -> str:
    return f"pol_{uuid.uuid4().hex[:14]}"


def new_audit_event_id() -> str:
    return f"saud_{uuid.uuid4().hex[:16]}"


def new_alert_id() -> str:
    return f"salrt_{uuid.uuid4().hex[:14]}"


PolicyEffect = Literal["allow", "deny", "require_approval"]


@dataclass(frozen=True)
class PolicyRequest:
    """Authorization evaluation request passed to the Central Policy Engine."""

    principal_id: str
    tenant_id: str
    action: str
    resource_type: str
    resource_id: str | None
    execution_id: str | None
    resource_tenant_id: str | None = None
    attributes: dict[str, Any] | None = None


@dataclass(frozen=True)
class PolicyDecision:
    """Auditable authorization decision produced by the Central Policy Engine."""

    effect: PolicyEffect
    policy_id: str | None
    reason_code: str
    policy_version: int | None = None
    obligations: tuple[str, ...] = ()


class SecurityPolicyCreate(BaseModel):
    """Input schema for creating a tenant-scoped security policy."""

    effect: PolicyEffect
    action: str = Field(..., min_length=1, max_length=128)
    resource_type: str = Field(default="*", min_length=1, max_length=64)
    conditions: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class SecurityPolicyUpdate(BaseModel):
    """Input schema for updating a security policy (increments version)."""

    effect: PolicyEffect | None = None
    action: str | None = Field(default=None, min_length=1, max_length=128)
    resource_type: str | None = Field(default=None, min_length=1, max_length=64)
    conditions: dict[str, Any] | None = None
    enabled: bool | None = None


class SecurityPolicyRecord(BaseModel):
    """Persisted versioned authorization policy."""

    policy_id: str
    tenant_id: str
    version: int = 1
    effect: PolicyEffect
    action: str
    resource_type: str = "*"
    conditions: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True
    updated_by: str
    updated_at: datetime = Field(default_factory=utc_now)


class AgentPermissionGrantUpdate(BaseModel):
    """Admin input for updating an agent's effective explicit permissions."""

    permissions: list[str] = Field(default_factory=list)
    resource_scope: str | None = None


class PolicySimulationRequest(BaseModel):
    """Diagnostic policy check request (does not bypass internal enforcement)."""

    action: str = Field(..., min_length=1)
    resource_type: str = Field(default="tool", min_length=1)
    resource_id: str | None = None
    resource_tenant_id: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)


class SecurityAuditEventRecord(BaseModel):
    """Append-only security decision audit event."""

    event_id: str = Field(default_factory=new_audit_event_id)
    tenant_id: str
    principal_id: str
    agent_id: str | None = None
    execution_id: str | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    decision: PolicyEffect
    policy_id: str | None = None
    policy_version: int | None = None
    reason_code: str
    correlation_id: str
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class SecurityAlertRecord(BaseModel):
    """Detected security threat alert."""

    alert_id: str = Field(default_factory=new_alert_id)
    tenant_id: str
    rule_id: str
    severity: Literal["warning", "critical"] = "critical"
    principal_id: str
    execution_id: str | None = None
    status: Literal["active", "resolved"] = "active"
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)
