"""Phase 4.18: Agent Deployment, Versioning & Release Management tables.

Revision ID: 8a9b0c1d2e3f
Revises: 7f8a9b0c1d2e
Create Date: 2026-12-08 01:20:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "8a9b0c1d2e3f"
down_revision: str | None = "7f8a9b0c1d2e"
branch_labels: str | None = None
depends_on: str | None = None

_JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "agent_releases",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("release_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("agent_id", sa.String(length=128), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("artifact_digest", sa.String(length=128), nullable=False),
        sa.Column("prompt_digest", sa.String(length=128), nullable=False),
        sa.Column("config_digest", sa.String(length=128), nullable=False),
        sa.Column("tool_versions", _JSON_TYPE, nullable=False),
        sa.Column("workflow_version", sa.String(length=64), nullable=True),
        sa.Column("model_provider", sa.String(length=64), nullable=False),
        sa.Column("model_name", sa.String(length=128), nullable=False),
        sa.Column("required_permissions", _JSON_TYPE, nullable=False),
        sa.Column("contract_version", sa.String(length=32), nullable=False),
        sa.Column("metadata", _JSON_TYPE, nullable=False),
        sa.Column("created_by", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "release_id", name="uq_agent_releases_tenant_id"),
        sa.UniqueConstraint("tenant_id", "agent_id", "version", name="uq_agent_releases_ver"),
    )
    op.create_index(op.f("ix_agent_releases_agent_id"), "agent_releases", ["agent_id"])
    op.create_index(op.f("ix_agent_releases_release_id"), "agent_releases", ["release_id"])
    op.create_index(op.f("ix_agent_releases_tenant_id"), "agent_releases", ["tenant_id"])

    op.create_table(
        "workflow_releases",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workflow_release_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("workflow_id", sa.String(length=128), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("graph_digest", sa.String(length=128), nullable=False),
        sa.Column("agent_release_ids", _JSON_TYPE, nullable=False),
        sa.Column("created_by", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id", "workflow_release_id", name="uq_workflow_releases_tenant_id"
        ),
    )
    op.create_index(op.f("ix_workflow_releases_tenant_id"), "workflow_releases", ["tenant_id"])

    op.create_table(
        "release_artifacts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("artifact_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("release_id", sa.String(length=128), nullable=False),
        sa.Column("artifact_type", sa.String(length=64), nullable=False),
        sa.Column("digest", sa.String(length=128), nullable=False),
        sa.Column("manifest_json", _JSON_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "artifact_id", name="uq_release_artifacts_tenant_id"),
    )
    op.create_index(op.f("ix_release_artifacts_release_id"), "release_artifacts", ["release_id"])

    op.create_table(
        "release_validation_runs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("run_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("release_id", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("evaluation_run_id", sa.String(length=128), nullable=True),
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "run_id", name="uq_rel_val_runs_tenant_id"),
    )
    op.create_index(
        op.f("ix_release_validation_runs_release_id"),
        "release_validation_runs",
        ["release_id"],
    )

    op.create_table(
        "release_validation_checks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("check_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("run_id", sa.String(length=128), nullable=False),
        sa.Column("gate_name", sa.String(length=64), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "check_id", name="uq_rel_val_checks_tenant_id"),
    )
    op.create_index(
        op.f("ix_release_validation_checks_run_id"), "release_validation_checks", ["run_id"]
    )

    op.create_table(
        "deployments",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("deployment_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("environment", sa.String(length=32), nullable=False),
        sa.Column("release_id", sa.String(length=128), nullable=False),
        sa.Column("previous_release_id", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("strategy", sa.String(length=32), nullable=False),
        sa.Column("rollout_percentage", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("approval_id", sa.String(length=128), nullable=True),
        sa.Column("actor_id", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "deployment_id", name="uq_deployments_tenant_id"),
    )
    op.create_index(op.f("ix_deployments_deployment_id"), "deployments", ["deployment_id"])
    op.create_index(op.f("ix_deployments_tenant_id"), "deployments", ["tenant_id"])

    op.create_table(
        "deployment_revisions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("rev_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("deployment_id", sa.String(length=128), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("release_id", sa.String(length=128), nullable=False),
        sa.Column("previous_release_id", sa.String(length=128), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("actor_id", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "rev_id", name="uq_dep_revisions_tenant_id"),
    )
    op.create_index(
        op.f("ix_deployment_revisions_deployment_id"),
        "deployment_revisions",
        ["deployment_id"],
    )

    op.create_table(
        "deployment_rollouts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("rollout_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("deployment_id", sa.String(length=128), nullable=False),
        sa.Column("stage_index", sa.Integer(), nullable=False),
        sa.Column("target_percentage", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "rollout_id", name="uq_dep_rollouts_tenant_id"),
    )
    op.create_index(
        op.f("ix_deployment_rollouts_deployment_id"), "deployment_rollouts", ["deployment_id"]
    )

    op.create_table(
        "deployment_health_checks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("health_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("deployment_id", sa.String(length=128), nullable=False),
        sa.Column("release_id", sa.String(length=128), nullable=False),
        sa.Column("error_rate", sa.Float(), nullable=False),
        sa.Column("citation_accuracy", sa.Float(), nullable=False),
        sa.Column("p95_latency_ms", sa.Float(), nullable=False),
        sa.Column("sample_size", sa.Integer(), nullable=False),
        sa.Column("healthy", sa.Boolean(), nullable=False),
        sa.Column("incident_id", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "health_id", name="uq_dep_health_tenant_id"),
    )
    op.create_index(
        op.f("ix_deployment_health_checks_deployment_id"),
        "deployment_health_checks",
        ["deployment_id"],
    )

    op.create_table(
        "release_audit_events",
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
        sa.UniqueConstraint("tenant_id", "event_id", name="uq_release_audit_tenant_id"),
    )
    op.create_index(
        op.f("ix_release_audit_events_entity_id"), "release_audit_events", ["entity_id"]
    )


def downgrade() -> None:
    op.drop_table("release_audit_events")
    op.drop_table("deployment_health_checks")
    op.drop_table("deployment_rollouts")
    op.drop_table("deployment_revisions")
    op.drop_table("deployments")
    op.drop_table("release_validation_checks")
    op.drop_table("release_validation_runs")
    op.drop_table("release_artifacts")
    op.drop_table("workflow_releases")
    op.drop_table("agent_releases")
