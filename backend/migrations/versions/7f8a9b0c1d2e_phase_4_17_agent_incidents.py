"""Phase 4.17: Agent Incident Management & Recovery tables.

Revision ID: 7f8a9b0c1d2e
Revises: 6e7f8a9b0c1d
Create Date: 2026-12-08 00:35:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "7f8a9b0c1d2e"
down_revision: str | None = "6e7f8a9b0c1d"
branch_labels: str | None = None
depends_on: str | None = None

_JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "incidents",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("incident_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("source_id", sa.String(length=128), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=True),
        sa.Column("fingerprint", sa.String(length=128), nullable=False),
        sa.Column("correlation_id", sa.String(length=128), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("signal_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "incident_id", name="uq_incidents_tenant_id"),
    )
    op.create_index(op.f("ix_incidents_incident_id"), "incidents", ["incident_id"])
    op.create_index(op.f("ix_incidents_tenant_id"), "incidents", ["tenant_id"])
    op.create_index(op.f("ix_incidents_fingerprint"), "incidents", ["fingerprint"])

    op.create_table(
        "incident_signals",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("signal_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("incident_id", sa.String(length=128), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("signal_type", sa.String(length=128), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=128), nullable=False),
        sa.Column("fingerprint", sa.String(length=128), nullable=False),
        sa.Column("correlation_id", sa.String(length=128), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("details", _JSON_TYPE, nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "signal_id", name="uq_inc_signals_tenant_id"),
    )
    op.create_index(op.f("ix_incident_signals_incident_id"), "incident_signals", ["incident_id"])
    op.create_index(op.f("ix_incident_signals_tenant_id"), "incident_signals", ["tenant_id"])

    op.create_table(
        "incident_events",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("event_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("incident_id", sa.String(length=128), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("actor_id", sa.String(length=128), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("details", _JSON_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "event_id", name="uq_inc_events_tenant_id"),
    )
    op.create_index(op.f("ix_incident_events_incident_id"), "incident_events", ["incident_id"])
    op.create_index(op.f("ix_incident_events_tenant_id"), "incident_events", ["tenant_id"])

    op.create_table(
        "incident_resource_links",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("link_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("incident_id", sa.String(length=128), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=128), nullable=False),
        sa.Column("impact_level", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "link_id", name="uq_inc_links_tenant_id"),
    )
    op.create_index(
        op.f("ix_incident_resource_links_incident_id"), "incident_resource_links", ["incident_id"]
    )
    op.create_index(
        op.f("ix_incident_resource_links_tenant_id"), "incident_resource_links", ["tenant_id"]
    )

    op.create_table(
        "incident_response_actions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("action_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("incident_id", sa.String(length=128), nullable=False),
        sa.Column("action_type", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("requested_by", sa.String(length=128), nullable=False),
        sa.Column("idempotency_key", sa.String(length=255), nullable=False),
        sa.Column("approval_id", sa.String(length=128), nullable=True),
        sa.Column("details", _JSON_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "action_id", name="uq_inc_actions_tenant_id"),
        sa.UniqueConstraint(
            "tenant_id", "incident_id", "idempotency_key", name="uq_inc_actions_idemp"
        ),
    )
    op.create_index(
        op.f("ix_incident_response_actions_incident_id"),
        "incident_response_actions",
        ["incident_id"],
    )
    op.create_index(
        op.f("ix_incident_response_actions_tenant_id"), "incident_response_actions", ["tenant_id"]
    )

    op.create_table(
        "incident_action_attempts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("attempt_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("action_id", sa.String(length=128), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("outcome", _JSON_TYPE, nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "attempt_id", name="uq_inc_attempts_tenant_id"),
    )
    op.create_index(
        op.f("ix_incident_action_attempts_action_id"), "incident_action_attempts", ["action_id"]
    )
    op.create_index(
        op.f("ix_incident_action_attempts_tenant_id"), "incident_action_attempts", ["tenant_id"]
    )

    op.create_table(
        "incident_verifications",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("verification_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("incident_id", sa.String(length=128), nullable=False),
        sa.Column("verified_by", sa.String(length=128), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("evidence_summary", sa.Text(), nullable=False),
        sa.Column("checks", _JSON_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "verification_id", name="uq_inc_verif_tenant_id"),
    )
    op.create_index(
        op.f("ix_incident_verifications_incident_id"), "incident_verifications", ["incident_id"]
    )
    op.create_index(
        op.f("ix_incident_verifications_tenant_id"), "incident_verifications", ["tenant_id"]
    )

    op.create_table(
        "incident_postmortems",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("postmortem_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("incident_id", sa.String(length=128), nullable=False),
        sa.Column("root_cause", sa.Text(), nullable=False),
        sa.Column("impact_summary", sa.Text(), nullable=False),
        sa.Column("corrective_actions", _JSON_TYPE, nullable=False),
        sa.Column("lessons_learned", sa.Text(), nullable=False),
        sa.Column("author_id", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "postmortem_id", name="uq_inc_postmortem_tenant_id"),
    )
    op.create_index(
        op.f("ix_incident_postmortems_incident_id"), "incident_postmortems", ["incident_id"]
    )
    op.create_index(
        op.f("ix_incident_postmortems_tenant_id"), "incident_postmortems", ["tenant_id"]
    )


def downgrade() -> None:
    op.drop_table("incident_postmortems")
    op.drop_table("incident_verifications")
    op.drop_table("incident_action_attempts")
    op.drop_table("incident_response_actions")
    op.drop_table("incident_resource_links")
    op.drop_table("incident_events")
    op.drop_table("incident_signals")
    op.drop_table("incidents")
