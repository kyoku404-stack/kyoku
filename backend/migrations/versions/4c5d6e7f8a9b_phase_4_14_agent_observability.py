"""Phase 4.14: Agent Monitoring & Observability execution_diagnostics table.

Revision ID: 4c5d6e7f8a9b
Revises: 3b4c5d6e7f8a
Create Date: 2026-12-05 22:15:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "4c5d6e7f8a9b"
down_revision: str | None = "3b4c5d6e7f8a"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "execution_diagnostics",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("diagnostic_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("execution_id", sa.String(length=128), nullable=False),
        sa.Column("workflow_execution_id", sa.String(length=128), nullable=True),
        sa.Column("agent_id", sa.String(length=128), nullable=True),
        sa.Column("trace_id", sa.String(length=128), nullable=False),
        sa.Column("service_version", sa.String(length=64), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("retry_count", sa.Integer(), nullable=False),
        sa.Column("token_usage", sa.Integer(), nullable=False),
        sa.Column("outcome", sa.String(length=32), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("diagnostic_id"),
    )
    op.create_index("ix_exec_diag_tenant_exec", "execution_diagnostics", ["tenant_id", "execution_id"])
    op.create_index("ix_exec_diag_tenant_trace", "execution_diagnostics", ["tenant_id", "trace_id"])
    op.create_index(op.f("ix_execution_diagnostics_diagnostic_id"), "execution_diagnostics", ["diagnostic_id"])
    op.create_index(op.f("ix_execution_diagnostics_tenant_id"), "execution_diagnostics", ["tenant_id"])
    op.create_index(op.f("ix_execution_diagnostics_execution_id"), "execution_diagnostics", ["execution_id"])
    op.create_index(op.f("ix_execution_diagnostics_workflow_execution_id"), "execution_diagnostics", ["workflow_execution_id"])
    op.create_index(op.f("ix_execution_diagnostics_agent_id"), "execution_diagnostics", ["agent_id"])
    op.create_index(op.f("ix_execution_diagnostics_trace_id"), "execution_diagnostics", ["trace_id"])
    op.create_index(op.f("ix_execution_diagnostics_outcome"), "execution_diagnostics", ["outcome"])


def downgrade() -> None:
    op.drop_table("execution_diagnostics")
