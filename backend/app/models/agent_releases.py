"""KEEP Phase 4.18 — Agent Deployment, Versioning & Release Management SQLAlchemy ORM Models."""

from __future__ import annotations

import datetime
from typing import Any

from backend.app.db.base import Base, UUIDPrimaryKeyMixin
from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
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


class AgentReleaseModel(Base, UUIDPrimaryKeyMixin):
    """Immutable agent release records."""

    __tablename__ = "agent_releases"
    __table_args__ = (
        UniqueConstraint("tenant_id", "release_id", name="uq_agent_releases_tenant_id"),
        UniqueConstraint("tenant_id", "agent_id", "version", name="uq_agent_releases_ver"),
    )

    release_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    agent_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, default="draft", nullable=False)
    artifact_digest: Mapped[str] = mapped_column(String(128), nullable=False)
    prompt_digest: Mapped[str] = mapped_column(String(128), nullable=False)
    config_digest: Mapped[str] = mapped_column(String(128), nullable=False)
    tool_versions: Mapped[list[str]] = mapped_column(_JSONVariant, default=list, nullable=False)
    workflow_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    model_provider: Mapped[str] = mapped_column(String(64), default="openai", nullable=False)
    model_name: Mapped[str] = mapped_column(String(128), default="gpt-4o", nullable=False)
    required_permissions: Mapped[list[str]] = mapped_column(
        _JSONVariant, default=list, nullable=False
    )
    contract_version: Mapped[str] = mapped_column(String(32), default="1.0", nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata", _JSONVariant, default=dict, nullable=False
    )
    created_by: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class WorkflowReleaseModel(Base, UUIDPrimaryKeyMixin):
    """Immutable workflow release records."""

    __tablename__ = "workflow_releases"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "workflow_release_id", name="uq_workflow_releases_tenant_id"
        ),
    )

    workflow_release_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    workflow_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    graph_digest: Mapped[str] = mapped_column(String(128), nullable=False)
    agent_release_ids: Mapped[list[str]] = mapped_column(
        _JSONVariant, default=list, nullable=False
    )
    created_by: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class ReleaseArtifactModel(Base, UUIDPrimaryKeyMixin):
    """Artifact references, digests, and manifests."""

    __tablename__ = "release_artifacts"
    __table_args__ = (
        UniqueConstraint("tenant_id", "artifact_id", name="uq_release_artifacts_tenant_id"),
    )

    artifact_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    release_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    artifact_type: Mapped[str] = mapped_column(String(64), nullable=False)
    digest: Mapped[str] = mapped_column(String(128), nullable=False)
    manifest_json: Mapped[dict[str, Any]] = mapped_column(_JSONVariant, default=dict, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class ReleaseValidationRunModel(Base, UUIDPrimaryKeyMixin):
    """Validation run metadata for a candidate release."""

    __tablename__ = "release_validation_runs"
    __table_args__ = (
        UniqueConstraint("tenant_id", "run_id", name="uq_rel_val_runs_tenant_id"),
    )

    run_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    release_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    evaluation_run_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    validated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class ReleaseValidationCheckModel(Base, UUIDPrimaryKeyMixin):
    """Individual validation gate outcomes (unit tests, evaluation, security, governance)."""

    __tablename__ = "release_validation_checks"
    __table_args__ = (
        UniqueConstraint("tenant_id", "check_id", name="uq_rel_val_checks_tenant_id"),
    )

    check_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    gate_name: Mapped[str] = mapped_column(String(64), nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    details: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class DeploymentModel(Base, UUIDPrimaryKeyMixin):
    """Environment-specific deployment state with optimistic revision locking."""

    __tablename__ = "deployments"
    __table_args__ = (
        UniqueConstraint("tenant_id", "deployment_id", name="uq_deployments_tenant_id"),
    )

    deployment_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    environment: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    release_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    previous_release_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    strategy: Mapped[str] = mapped_column(String(32), default="canary", nullable=False)
    rollout_percentage: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    approval_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    actor_id: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class DeploymentRevisionModel(Base, UUIDPrimaryKeyMixin):
    """Historical active-release pointer changes for auditability and rollback provenance."""

    __tablename__ = "deployment_revisions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "rev_id", name="uq_dep_revisions_tenant_id"),
    )

    rev_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    deployment_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    release_id: Mapped[str] = mapped_column(String(128), nullable=False)
    previous_release_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class DeploymentRolloutModel(Base, UUIDPrimaryKeyMixin):
    """Canary stages and routing percentages."""

    __tablename__ = "deployment_rollouts"
    __table_args__ = (
        UniqueConstraint("tenant_id", "rollout_id", name="uq_dep_rollouts_tenant_id"),
    )

    rollout_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    deployment_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    stage_index: Mapped[int] = mapped_column(Integer, nullable=False)
    target_percentage: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class DeploymentHealthCheckModel(Base, UUIDPrimaryKeyMixin):
    """Health observations and regression gate results."""

    __tablename__ = "deployment_health_checks"
    __table_args__ = (
        UniqueConstraint("tenant_id", "health_id", name="uq_dep_health_tenant_id"),
    )

    health_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    deployment_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    release_id: Mapped[str] = mapped_column(String(128), nullable=False)
    error_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    citation_accuracy: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    p95_latency_ms: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    sample_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    healthy: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    incident_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class ReleaseAuditEventModel(Base, UUIDPrimaryKeyMixin):
    """Actor, action, and release-history audit records."""

    __tablename__ = "release_audit_events"
    __table_args__ = (
        UniqueConstraint("tenant_id", "event_id", name="uq_release_audit_tenant_id"),
    )

    event_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(128), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(_JSONVariant, default=dict, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
