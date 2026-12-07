"""Phase 4.16: Agent Governance, Compliance & Risk Management tables.

Revision ID: 6e7f8a9b0c1d
Revises: 5d6e7f8a9b0c
Create Date: 2026-12-07 22:15:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "6e7f8a9b0c1d"
down_revision: str | None = "5d6e7f8a9b0c"
branch_labels: str | None = None
depends_on: str | None = None

_JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "governance_targets",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("external_ref_id", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("purpose", sa.Text(), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=False),
        sa.Column("intended_users", _JSON_TYPE, nullable=False),
        sa.Column("metadata", _JSON_TYPE, nullable=False),
        sa.Column("activation_status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "target_id", name="uq_gov_targets_tenant_target"),
        sa.UniqueConstraint(
            "tenant_id", "target_type", "external_ref_id", name="uq_gov_targets_tenant_ref"
        ),
    )
    op.create_index(op.f("ix_governance_targets_target_id"), "governance_targets", ["target_id"])
    op.create_index(op.f("ix_governance_targets_tenant_id"), "governance_targets", ["tenant_id"])

    op.create_table(
        "governance_requirements",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("requirement_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("applicable_to", _JSON_TYPE, nullable=False),
        sa.Column("required_evidence_types", _JSON_TYPE, nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id", "requirement_id", "version", name="uq_gov_requirements_tenant_ver"
        ),
    )
    op.create_index(
        op.f("ix_governance_requirements_requirement_id"),
        "governance_requirements",
        ["requirement_id"],
    )
    op.create_index(
        op.f("ix_governance_requirements_tenant_id"), "governance_requirements", ["tenant_id"]
    )

    op.create_table(
        "governance_assessments",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("assessment_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("requirement_version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("applicable_requirement_ids", _JSON_TYPE, nullable=False),
        sa.Column("satisfied_requirement_ids", _JSON_TYPE, nullable=False),
        sa.Column("unsatisfied_requirement_ids", _JSON_TYPE, nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "assessment_id", name="uq_gov_assessments_tenant_id"),
    )
    op.create_index(
        op.f("ix_governance_assessments_assessment_id"),
        "governance_assessments",
        ["assessment_id"],
    )
    op.create_index(
        op.f("ix_governance_assessments_tenant_id"), "governance_assessments", ["tenant_id"]
    )

    op.create_table(
        "governance_findings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("finding_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("assessment_id", sa.String(length=128), nullable=False),
        sa.Column("requirement_id", sa.String(length=128), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "finding_id", name="uq_gov_findings_tenant_id"),
    )
    op.create_index(
        op.f("ix_governance_findings_assessment_id"), "governance_findings", ["assessment_id"]
    )
    op.create_index(op.f("ix_governance_findings_tenant_id"), "governance_findings", ["tenant_id"])

    op.create_table(
        "governance_decisions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("decision_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("requirement_version", sa.Integer(), nullable=False),
        sa.Column("evidence_ids", _JSON_TYPE, nullable=False),
        sa.Column("conditions", _JSON_TYPE, nullable=False),
        sa.Column("reviewer_id", sa.String(length=128), nullable=True),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("review_due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "decision_id", name="uq_gov_decisions_tenant_id"),
    )
    op.create_index(
        op.f("ix_governance_decisions_target_id"), "governance_decisions", ["target_id"]
    )
    op.create_index(
        op.f("ix_governance_decisions_tenant_id"), "governance_decisions", ["tenant_id"]
    )

    op.create_table(
        "governance_evidence",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("evidence_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("source_record_id", sa.String(length=128), nullable=False),
        sa.Column("requirement_id", sa.String(length=128), nullable=False),
        sa.Column("source_version", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata", _JSON_TYPE, nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "evidence_id", name="uq_gov_evidence_tenant_id"),
    )
    op.create_index(op.f("ix_governance_evidence_target_id"), "governance_evidence", ["target_id"])
    op.create_index(op.f("ix_governance_evidence_tenant_id"), "governance_evidence", ["tenant_id"])

    op.create_table(
        "risk_register",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("risk_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("likelihood", sa.Integer(), nullable=False),
        sa.Column("impact", sa.Integer(), nullable=False),
        sa.Column("inherent_score", sa.Integer(), nullable=False),
        sa.Column("residual_score", sa.Integer(), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("review_due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acceptance_details", _JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "risk_id", name="uq_risk_register_tenant_id"),
    )
    op.create_index(op.f("ix_risk_register_target_id"), "risk_register", ["target_id"])
    op.create_index(op.f("ix_risk_register_tenant_id"), "risk_register", ["tenant_id"])

    op.create_table(
        "risk_mitigations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("mitigation_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("risk_id", sa.String(length=128), nullable=False),
        sa.Column("action_plan", sa.Text(), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=True),
        sa.Column("due_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "mitigation_id", name="uq_risk_mitigations_tenant_id"),
    )
    op.create_index(op.f("ix_risk_mitigations_risk_id"), "risk_mitigations", ["risk_id"])
    op.create_index(op.f("ix_risk_mitigations_tenant_id"), "risk_mitigations", ["tenant_id"])

    op.create_table(
        "governance_reviews",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("review_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("reviewer_id", sa.String(length=128), nullable=True),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "review_id", name="uq_gov_reviews_tenant_id"),
    )
    op.create_index(op.f("ix_governance_reviews_target_id"), "governance_reviews", ["target_id"])
    op.create_index(op.f("ix_governance_reviews_tenant_id"), "governance_reviews", ["tenant_id"])

    op.create_table(
        "governance_audit_events",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("event_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=128), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("actor_id", sa.String(length=128), nullable=False),
        sa.Column("details", _JSON_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "event_id", name="uq_gov_audit_tenant_id"),
    )
    op.create_index(
        op.f("ix_governance_audit_events_entity_id"), "governance_audit_events", ["entity_id"]
    )
    op.create_index(
        op.f("ix_governance_audit_events_tenant_id"), "governance_audit_events", ["tenant_id"]
    )


def downgrade() -> None:
    op.drop_table("governance_audit_events")
    op.drop_table("governance_reviews")
    op.drop_table("risk_mitigations")
    op.drop_table("risk_register")
    op.drop_table("governance_evidence")
    op.drop_table("governance_decisions")
    op.drop_table("governance_findings")
    op.drop_table("governance_assessments")
    op.drop_table("governance_requirements")
    op.drop_table("governance_targets")
