"""Phase 4.15: Agent Security, Permissions & Governance tables.

Revision ID: 5d6e7f8a9b0c
Revises: 4c5d6e7f8a9b
Create Date: 2026-12-07 21:30:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "5d6e7f8a9b0c"
down_revision: str | None = "4c5d6e7f8a9b"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "security_principals",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("principal_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("principal_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "principal_id", name="uq_sec_principals_tenant_id"),
    )
    op.create_index(op.f("ix_security_principals_principal_id"), "security_principals", ["principal_id"])
    op.create_index(op.f("ix_security_principals_tenant_id"), "security_principals", ["tenant_id"])

    op.create_table(
        "security_roles",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("role_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "role_id", name="uq_sec_roles_tenant_role"),
    )
    op.create_index(op.f("ix_security_roles_role_id"), "security_roles", ["role_id"])
    op.create_index(op.f("ix_security_roles_tenant_id"), "security_roles", ["tenant_id"])

    op.create_table(
        "security_role_permissions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("role_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("permission", sa.String(length=128), nullable=False),
        sa.Column("scope", sa.String(length=128), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "role_id", "permission", name="uq_sec_role_perms"),
    )
    op.create_index(op.f("ix_security_role_permissions_role_id"), "security_role_permissions", ["role_id"])
    op.create_index(op.f("ix_security_role_permissions_tenant_id"), "security_role_permissions", ["tenant_id"])

    op.create_table(
        "security_principal_assignments",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("assignment_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("principal_id", sa.String(length=128), nullable=False),
        sa.Column("role_id", sa.String(length=128), nullable=True),
        sa.Column("explicit_permissions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("resource_scope", sa.String(length=255), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("assignment_id"),
    )
    op.create_index("ix_sec_assign_tenant_principal", "security_principal_assignments", ["tenant_id", "principal_id"])
    op.create_index(op.f("ix_security_principal_assignments_assignment_id"), "security_principal_assignments", ["assignment_id"])
    op.create_index(op.f("ix_security_principal_assignments_tenant_id"), "security_principal_assignments", ["tenant_id"])
    op.create_index(op.f("ix_security_principal_assignments_principal_id"), "security_principal_assignments", ["principal_id"])

    op.create_table(
        "security_policies",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("policy_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("effect", sa.String(length=32), nullable=False),
        sa.Column("action", sa.String(length=128), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("conditions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("updated_by", sa.String(length=128), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("policy_id"),
    )
    op.create_index("ix_sec_policies_tenant_action", "security_policies", ["tenant_id", "action"])
    op.create_index(op.f("ix_security_policies_policy_id"), "security_policies", ["policy_id"])
    op.create_index(op.f("ix_security_policies_tenant_id"), "security_policies", ["tenant_id"])
    op.create_index(op.f("ix_security_policies_action"), "security_policies", ["action"])

    op.create_table(
        "security_audit_events",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("event_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("principal_id", sa.String(length=128), nullable=False),
        sa.Column("agent_id", sa.String(length=128), nullable=True),
        sa.Column("execution_id", sa.String(length=128), nullable=True),
        sa.Column("action", sa.String(length=128), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=255), nullable=True),
        sa.Column("decision", sa.String(length=32), nullable=False),
        sa.Column("policy_id", sa.String(length=128), nullable=True),
        sa.Column("policy_version", sa.Integer(), nullable=True),
        sa.Column("reason_code", sa.String(length=64), nullable=False),
        sa.Column("correlation_id", sa.String(length=128), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id"),
    )
    op.create_index("ix_sec_audit_tenant_principal", "security_audit_events", ["tenant_id", "principal_id"])
    op.create_index("ix_sec_audit_tenant_exec", "security_audit_events", ["tenant_id", "execution_id"])
    op.create_index(op.f("ix_security_audit_events_event_id"), "security_audit_events", ["event_id"])
    op.create_index(op.f("ix_security_audit_events_tenant_id"), "security_audit_events", ["tenant_id"])
    op.create_index(op.f("ix_security_audit_events_principal_id"), "security_audit_events", ["principal_id"])
    op.create_index(op.f("ix_security_audit_events_execution_id"), "security_audit_events", ["execution_id"])
    op.create_index(op.f("ix_security_audit_events_action"), "security_audit_events", ["action"])
    op.create_index(op.f("ix_security_audit_events_decision"), "security_audit_events", ["decision"])

    op.create_table(
        "security_alerts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("alert_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("rule_id", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("principal_id", sa.String(length=128), nullable=False),
        sa.Column("execution_id", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("alert_id"),
    )
    op.create_index("ix_sec_alerts_tenant_status", "security_alerts", ["tenant_id", "status"])
    op.create_index(op.f("ix_security_alerts_alert_id"), "security_alerts", ["alert_id"])
    op.create_index(op.f("ix_security_alerts_tenant_id"), "security_alerts", ["tenant_id"])
    op.create_index(op.f("ix_security_alerts_rule_id"), "security_alerts", ["rule_id"])


def downgrade() -> None:
    op.drop_table("security_alerts")
    op.drop_table("security_audit_events")
    op.drop_table("security_policies")
    op.drop_table("security_principal_assignments")
    op.drop_table("security_role_permissions")
    op.drop_table("security_roles")
    op.drop_table("security_principals")
