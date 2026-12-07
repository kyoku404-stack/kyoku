"""KEEP Phase 4.15 — Trusted Principal & Assignment Contracts."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(UTC)


PrincipalType = Literal["user", "service", "agent"]
PrincipalStatus = Literal["active", "suspended", "revoked"]


class SecurityPrincipalRecord(BaseModel):
    """Server-side principal record for users, services, and AI agents."""

    principal_id: str
    tenant_id: str
    principal_type: PrincipalType
    status: PrincipalStatus = "active"
    created_at: datetime = Field(default_factory=utc_now)


class RoleRecord(BaseModel):
    """Versioned role definition."""

    role_id: str
    tenant_id: str
    name: str
    permissions: list[str] = Field(default_factory=list)
    version: int = 1


class PrincipalAssignmentRecord(BaseModel):
    """Maps a principal to roles or explicit scoped permissions."""

    assignment_id: str
    tenant_id: str
    principal_id: str
    role_id: str | None = None
    explicit_permissions: list[str] = Field(default_factory=list)
    resource_scope: str | None = None
    expires_at: datetime | None = None
