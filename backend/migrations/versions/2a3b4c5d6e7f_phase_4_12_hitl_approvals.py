"""Phase 4.12: Human-in-the-Loop (HITL) & Approval System tables.

Revision ID: 2a3b4c5d6e7f
Revises: 1f2a3b4c5d6e
Create Date: 2026-12-05 21:20:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "2a3b4c5d6e7f"
down_revision: str | None = "1f2a3b4c5d6e"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "approval_requests",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("approval_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("requester_id", sa.String(length=128), nullable=False),
        sa.Column("workflow_execution_id", sa.String(length=128), nullable=True),
        sa.Column("tool_call_id", sa.String(length=128), nullable=True),
        sa.Column("action_type", sa.String(length=128), nullable=False),
        sa.Column("action_summary", sa.Text(), nullable=False),
        sa.Column("action_digest", sa.String(length=128), nullable=False),
        sa.Column("action_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence_refs", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("risk_level", sa.String(length=32), nullable=False),
        sa.Column("policy_version", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("required_approvals", sa.Integer(), nullable=False),
        sa.Column("allowed_approver_roles", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("target_resource_ref", sa.String(length=255), nullable=True),
        sa.Column("action_version", sa.String(length=64), nullable=True),
        sa.Column("idempotency_key", sa.String(length=255), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("execution_claim_id", sa.String(length=128), nullable=True),
        sa.Column("execution_outcome", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("required_approvals >= 1", name="ck_approval_requests_required_approvals_pos"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("approval_id"),
        sa.UniqueConstraint("tenant_id", "idempotency_key", name="uq_approval_requests_tenant_idempotency"),
    )
    op.create_index("ix_approval_requests_tenant_status", "approval_requests", ["tenant_id", "status"])
    op.create_index("ix_approval_requests_tenant_created", "approval_requests", ["tenant_id", "created_at"])
    op.create_index("ix_approval_requests_pending_expiry", "approval_requests", ["status", "expires_at"])
    op.create_index(op.f("ix_approval_requests_approval_id"), "approval_requests", ["approval_id"])
    op.create_index(op.f("ix_approval_requests_tenant_id"), "approval_requests", ["tenant_id"])
    op.create_index(op.f("ix_approval_requests_requester_id"), "approval_requests", ["requester_id"])
    op.create_index(op.f("ix_approval_requests_workflow_execution_id"), "approval_requests", ["workflow_execution_id"])
    op.create_index(op.f("ix_approval_requests_tool_call_id"), "approval_requests", ["tool_call_id"])
    op.create_index(op.f("ix_approval_requests_action_type"), "approval_requests", ["action_type"])
    op.create_index(op.f("ix_approval_requests_action_digest"), "approval_requests", ["action_digest"])
    op.create_index(op.f("ix_approval_requests_status"), "approval_requests", ["status"])
    op.create_index(op.f("ix_approval_requests_expires_at"), "approval_requests", ["expires_at"])

    op.create_table(
        "approval_decisions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("decision_id", sa.String(length=128), nullable=False),
        sa.Column("approval_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("approver_id", sa.String(length=128), nullable=False),
        sa.Column("decision", sa.String(length=16), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("decision_id"),
        sa.UniqueConstraint("approval_id", "approver_id", name="uq_approval_decisions_approval_approver"),
    )
    op.create_index("ix_approval_decisions_tenant_approval", "approval_decisions", ["tenant_id", "approval_id"])
    op.create_index(op.f("ix_approval_decisions_decision_id"), "approval_decisions", ["decision_id"])
    op.create_index(op.f("ix_approval_decisions_approval_id"), "approval_decisions", ["approval_id"])
    op.create_index(op.f("ix_approval_decisions_tenant_id"), "approval_decisions", ["tenant_id"])

    op.create_table(
        "approval_audit_events",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("event_id", sa.String(length=128), nullable=False),
        sa.Column("approval_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("actor_id", sa.String(length=128), nullable=False),
        sa.Column("from_status", sa.String(length=32), nullable=True),
        sa.Column("to_status", sa.String(length=32), nullable=True),
        sa.Column("action_digest", sa.String(length=128), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id"),
    )
    op.create_index("ix_approval_audit_tenant_approval", "approval_audit_events", ["tenant_id", "approval_id"])
    op.create_index(op.f("ix_approval_audit_events_event_id"), "approval_audit_events", ["event_id"])
    op.create_index(op.f("ix_approval_audit_events_approval_id"), "approval_audit_events", ["approval_id"])
    op.create_index(op.f("ix_approval_audit_events_tenant_id"), "approval_audit_events", ["tenant_id"])
    op.create_index(op.f("ix_approval_audit_events_action"), "approval_audit_events", ["action"])

    op.create_table(
        "approval_notifications",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("notification_id", sa.String(length=128), nullable=False),
        sa.Column("approval_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("recipient_id", sa.String(length=128), nullable=True),
        sa.Column("recipient_role", sa.String(length=64), nullable=True),
        sa.Column("channel", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("notification_id"),
    )
    op.create_index("ix_approval_notif_tenant_approval", "approval_notifications", ["tenant_id", "approval_id"])
    op.create_index(op.f("ix_approval_notifications_notification_id"), "approval_notifications", ["notification_id"])
    op.create_index(op.f("ix_approval_notifications_approval_id"), "approval_notifications", ["approval_id"])
    op.create_index(op.f("ix_approval_notifications_tenant_id"), "approval_notifications", ["tenant_id"])
    op.create_index(op.f("ix_approval_notifications_recipient_id"), "approval_notifications", ["recipient_id"])

    op.create_table(
        "approval_execution_links",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("link_id", sa.String(length=128), nullable=False),
        sa.Column("approval_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("workflow_execution_id", sa.String(length=128), nullable=True),
        sa.Column("tool_call_id", sa.String(length=128), nullable=True),
        sa.Column("execution_claim_id", sa.String(length=128), nullable=True),
        sa.Column("reconciliation_status", sa.String(length=32), nullable=False),
        sa.Column("external_ref", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("link_id"),
        sa.UniqueConstraint("approval_id", name="uq_approval_execution_links_approval"),
    )
    op.create_index("ix_approval_exec_link_tenant_wf", "approval_execution_links", ["tenant_id", "workflow_execution_id"])
    op.create_index(op.f("ix_approval_execution_links_link_id"), "approval_execution_links", ["link_id"])
    op.create_index(op.f("ix_approval_execution_links_approval_id"), "approval_execution_links", ["approval_id"])
    op.create_index(op.f("ix_approval_execution_links_tenant_id"), "approval_execution_links", ["tenant_id"])
    op.create_index(
        op.f("ix_approval_execution_links_workflow_execution_id"),
        "approval_execution_links",
        ["workflow_execution_id"],
    )
    op.create_index(op.f("ix_approval_execution_links_tool_call_id"), "approval_execution_links", ["tool_call_id"])


def downgrade() -> None:
    op.drop_table("approval_execution_links")
    op.drop_table("approval_notifications")
    op.drop_table("approval_audit_events")
    op.drop_table("approval_decisions")
    op.drop_table("approval_requests")
