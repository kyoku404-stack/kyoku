"""KEEP Phase 4.17 — Agent Incident Management & Recovery SQLAlchemy ORM Models."""

from __future__ import annotations

import datetime
from typing import Any

from backend.app.db.base import Base, UUIDPrimaryKeyMixin
from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

_JSONVariant = JSON().with_variant(JSONB(), "postgresql")


def _utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


class IncidentModel(Base, UUIDPrimaryKeyMixin):
    """Current incident state, ownership, deduplication fingerprint, and correlation."""

    __tablename__ = "incidents"
    __table_args__ = (
        UniqueConstraint("tenant_id", "incident_id", name="uq_incidents_tenant_id"),
    )

    incident_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="operational", nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[str] = mapped_column(String(128), nullable=False)
    owner_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    fingerprint: Mapped[str] = mapped_column(String(128), index=True, default="", nullable=False)
    correlation_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    signal_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class IncidentSignalModel(Base, UUIDPrimaryKeyMixin):
    """Source monitoring, security, or evaluation signals linked to incidents."""

    __tablename__ = "incident_signals"
    __table_args__ = (
        UniqueConstraint("tenant_id", "signal_id", name="uq_inc_signals_tenant_id"),
    )

    signal_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    incident_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    signal_type: Mapped[str] = mapped_column(String(128), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    fingerprint: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    correlation_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    occurred_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    details: Mapped[dict[str, Any]] = mapped_column(_JSONVariant, default=dict, nullable=False)


class IncidentEventModel(Base, UUIDPrimaryKeyMixin):
    """Append-oriented chronological incident timeline."""

    __tablename__ = "incident_events"
    __table_args__ = (
        UniqueConstraint("tenant_id", "event_id", name="uq_inc_events_tenant_id"),
    )

    event_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    incident_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(128), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(_JSONVariant, default=dict, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class IncidentResourceLinkModel(Base, UUIDPrimaryKeyMixin):
    """Affected executions, agents, tools, and dependencies linked to an incident."""

    __tablename__ = "incident_resource_links"
    __table_args__ = (
        UniqueConstraint("tenant_id", "link_id", name="uq_inc_links_tenant_id"),
    )

    link_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    incident_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    impact_level: Mapped[str] = mapped_column(String(32), default="affected", nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class IncidentResponseActionModel(Base, UUIDPrimaryKeyMixin):
    """Requested containment and recovery actions with idempotency keys."""

    __tablename__ = "incident_response_actions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "action_id", name="uq_inc_actions_tenant_id"),
        UniqueConstraint(
            "tenant_id", "incident_id", "idempotency_key", name="uq_inc_actions_idemp"
        ),
    )

    action_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    incident_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    action_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    requested_by: Mapped[str] = mapped_column(String(128), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    approval_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column(_JSONVariant, default=dict, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class IncidentActionAttemptModel(Base, UUIDPrimaryKeyMixin):
    """Execution attempt results, retries, and failure outcomes for response actions."""

    __tablename__ = "incident_action_attempts"
    __table_args__ = (
        UniqueConstraint("tenant_id", "attempt_id", name="uq_inc_attempts_tenant_id"),
    )

    attempt_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    action_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    outcome: Mapped[dict[str, Any]] = mapped_column(_JSONVariant, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class IncidentVerificationModel(Base, UUIDPrimaryKeyMixin):
    """Evidence confirming recovery succeeded before incident resolution."""

    __tablename__ = "incident_verifications"
    __table_args__ = (
        UniqueConstraint("tenant_id", "verification_id", name="uq_inc_verif_tenant_id"),
    )

    verification_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    incident_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    verified_by: Mapped[str] = mapped_column(String(128), nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    evidence_summary: Mapped[str] = mapped_column(Text, nullable=False)
    checks: Mapped[dict[str, Any]] = mapped_column(_JSONVariant, default=dict, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class IncidentPostmortemModel(Base, UUIDPrimaryKeyMixin):
    """Post-incident review capturing root cause, impact, and corrective actions."""

    __tablename__ = "incident_postmortems"
    __table_args__ = (
        UniqueConstraint("tenant_id", "postmortem_id", name="uq_inc_postmortem_tenant_id"),
    )

    postmortem_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    incident_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    impact_summary: Mapped[str] = mapped_column(Text, nullable=False)
    corrective_actions: Mapped[list[str]] = mapped_column(
        _JSONVariant, default=list, nullable=False
    )
    lessons_learned: Mapped[str] = mapped_column(Text, default="", nullable=False)
    author_id: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
