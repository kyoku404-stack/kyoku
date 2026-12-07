"""KEEP Phase 4.16 — Agent Governance, Compliance & Risk Management SQLAlchemy ORM Models."""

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


class GovernanceTargetModel(Base, UUIDPrimaryKeyMixin):
    """Registry of governed agents, tools, and workflows."""

    __tablename__ = "governance_targets"
    __table_args__ = (
        UniqueConstraint("tenant_id", "target_id", name="uq_gov_targets_tenant_target"),
        UniqueConstraint(
            "tenant_id",
            "target_type",
            "external_ref_id",
            name="uq_gov_targets_tenant_ref",
        ),
    )

    target_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    external_ref_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    owner_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    intended_users: Mapped[list[str]] = mapped_column(_JSONVariant, default=list, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata", _JSONVariant, default=dict, nullable=False
    )
    activation_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class GovernanceRequirementModel(Base, UUIDPrimaryKeyMixin):
    """Versioned organizational governance requirements."""

    __tablename__ = "governance_requirements"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "requirement_id",
            "version",
            name="uq_gov_requirements_tenant_ver",
        ),
    )

    requirement_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    applicable_to: Mapped[list[str]] = mapped_column(_JSONVariant, default=list, nullable=False)
    required_evidence_types: Mapped[list[str]] = mapped_column(
        _JSONVariant, default=list, nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class GovernanceAssessmentModel(Base, UUIDPrimaryKeyMixin):
    """Point-in-time governance assessment runs and outcomes."""

    __tablename__ = "governance_assessments"
    __table_args__ = (
        UniqueConstraint("tenant_id", "assessment_id", name="uq_gov_assessments_tenant_id"),
    )

    assessment_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    requirement_version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    applicable_requirement_ids: Mapped[list[str]] = mapped_column(
        _JSONVariant, default=list, nullable=False
    )
    satisfied_requirement_ids: Mapped[list[str]] = mapped_column(
        _JSONVariant, default=list, nullable=False
    )
    unsatisfied_requirement_ids: Mapped[list[str]] = mapped_column(
        _JSONVariant, default=list, nullable=False
    )
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class GovernanceFindingModel(Base, UUIDPrimaryKeyMixin):
    """Identified control gaps and failures from governance assessments."""

    __tablename__ = "governance_findings"
    __table_args__ = (
        UniqueConstraint("tenant_id", "finding_id", name="uq_gov_findings_tenant_id"),
    )

    finding_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    assessment_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    requirement_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class GovernanceDecisionModel(Base, UUIDPrimaryKeyMixin):
    """Immutable historical governance decisions and conditions."""

    __tablename__ = "governance_decisions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "decision_id", name="uq_gov_decisions_tenant_id"),
    )

    decision_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    requirement_version: Mapped[int] = mapped_column(Integer, nullable=False)
    evidence_ids: Mapped[list[str]] = mapped_column(_JSONVariant, default=list, nullable=False)
    conditions: Mapped[list[str]] = mapped_column(_JSONVariant, default=list, nullable=False)
    reviewer_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    review_due_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class GovernanceEvidenceModel(Base, UUIDPrimaryKeyMixin):
    """Reference-only compliance evidence pointers and verification state."""

    __tablename__ = "governance_evidence"
    __table_args__ = (
        UniqueConstraint("tenant_id", "evidence_id", name="uq_gov_evidence_tenant_id"),
    )

    evidence_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    requirement_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    source_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    collected_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    expires_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata", _JSONVariant, default=dict, nullable=False
    )


class RiskRegisterModel(Base, UUIDPrimaryKeyMixin):
    """AI risk register with inherent & residual scoring and ownership."""

    __tablename__ = "risk_register"
    __table_args__ = (UniqueConstraint("tenant_id", "risk_id", name="uq_risk_register_tenant_id"),)

    risk_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    likelihood: Mapped[int] = mapped_column(Integer, nullable=False)
    impact: Mapped[int] = mapped_column(Integer, nullable=False)
    inherent_score: Mapped[int] = mapped_column(Integer, nullable=False)
    residual_score: Mapped[int] = mapped_column(Integer, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    owner_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    review_due_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    acceptance_details: Mapped[dict[str, Any] | None] = mapped_column(_JSONVariant, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class RiskMitigationModel(Base, UUIDPrimaryKeyMixin):
    """Remediation plans and due dates attached to risk records."""

    __tablename__ = "risk_mitigations"
    __table_args__ = (
        UniqueConstraint("tenant_id", "mitigation_id", name="uq_risk_mitigations_tenant_id"),
    )

    mitigation_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    risk_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    action_plan: Mapped[str] = mapped_column(Text, nullable=False)
    owner_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    due_date: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False)
    completed_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class GovernanceReviewModel(Base, UUIDPrimaryKeyMixin):
    """Scheduled and completed periodic governance reviews."""

    __tablename__ = "governance_reviews"
    __table_args__ = (
        UniqueConstraint("tenant_id", "review_id", name="uq_gov_reviews_tenant_id"),
    )

    review_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    reviewer_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    scheduled_for: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), default="scheduled", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class GovernanceAuditEventModel(Base, UUIDPrimaryKeyMixin):
    """Append-only governance change history."""

    __tablename__ = "governance_audit_events"
    __table_args__ = (
        UniqueConstraint("tenant_id", "event_id", name="uq_gov_audit_tenant_id"),
    )

    event_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    entity_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(_JSONVariant, default=dict, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
