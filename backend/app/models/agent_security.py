"""KEEP Phase 4.15 — Agent Security, Permissions & Governance SQLAlchemy ORM Models."""

from __future__ import annotations

import datetime
from typing import Any

from backend.app.db.base import Base, UUIDPrimaryKeyMixin
from sqlalchemy import (
    Boolean,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column


def _utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


class SecurityPrincipalModel(Base, UUIDPrimaryKeyMixin):
    """Represents verified user, service, and AI agent principals."""

    __tablename__ = "security_principals"
    __table_args__ = (
        UniqueConstraint("tenant_id", "principal_id", name="uq_sec_principals_tenant_id"),
    )

    principal_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    principal_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class SecurityRoleModel(Base, UUIDPrimaryKeyMixin):
    """Defines reusable least-privilege roles."""

    __tablename__ = "security_roles"
    __table_args__ = (
        UniqueConstraint("tenant_id", "role_id", name="uq_sec_roles_tenant_role"),
    )

    role_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class SecurityRolePermissionModel(Base, UUIDPrimaryKeyMixin):
    """Defines action permission grants attached to a role."""

    __tablename__ = "security_role_permissions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "role_id", "permission", name="uq_sec_role_perms"),
    )

    role_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    permission: Mapped[str] = mapped_column(String(128), nullable=False)
    scope: Mapped[str] = mapped_column(String(128), default="tenant", nullable=False)


class SecurityPrincipalAssignmentModel(Base, UUIDPrimaryKeyMixin):
    """Maps principals to roles or explicit scoped permissions."""

    __tablename__ = "security_principal_assignments"
    __table_args__ = (
        Index("ix_sec_assign_tenant_principal", "tenant_id", "principal_id"),
    )

    assignment_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    principal_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    role_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    explicit_permissions: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    resource_scope: Mapped[str | None] = mapped_column(String(255), nullable=True)
    expires_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityPolicyModel(Base, UUIDPrimaryKeyMixin):
    """Stores versioned authorization policies."""

    __tablename__ = "security_policies"
    __table_args__ = (
        Index("ix_sec_policies_tenant_action", "tenant_id", "action"),
    )

    policy_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    effect: Mapped[str] = mapped_column(String(32), nullable=False)
    action: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), default="*", nullable=False)
    conditions: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_by: Mapped[str] = mapped_column(String(128), nullable=False)
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class SecurityAuditEventModel(Base, UUIDPrimaryKeyMixin):
    """Append-only authorization and security audit event log."""

    __tablename__ = "security_audit_events"
    __table_args__ = (
        Index("ix_sec_audit_tenant_principal", "tenant_id", "principal_id"),
        Index("ix_sec_audit_tenant_exec", "tenant_id", "execution_id"),
    )

    event_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    principal_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    agent_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    execution_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    action: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    decision: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    policy_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    policy_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason_code: Mapped[str] = mapped_column(String(64), nullable=False)
    correlation_id: Mapped[str] = mapped_column(String(128), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class SecurityAlertModel(Base, UUIDPrimaryKeyMixin):
    """Tracks detected agent security threat alerts."""

    __tablename__ = "security_alerts"
    __table_args__ = (
        Index("ix_sec_alerts_tenant_status", "tenant_id", "status"),
    )

    alert_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    rule_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    principal_id: Mapped[str] = mapped_column(String(128), nullable=False)
    execution_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
