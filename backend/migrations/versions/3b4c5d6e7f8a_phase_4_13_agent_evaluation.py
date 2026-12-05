"""Phase 4.13: Agent Evaluation & Benchmarking tables.

Revision ID: 3b4c5d6e7f8a
Revises: 2a3b4c5d6e7f
Create Date: 2026-12-05 21:45:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "3b4c5d6e7f8a"
down_revision: str | None = "2a3b4c5d6e7f"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "evaluation_datasets",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("dataset_id", sa.String(length=128), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("capability", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("owner", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("case_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_id", "version", name="uq_eval_datasets_id_version"),
    )
    op.create_index(op.f("ix_evaluation_datasets_dataset_id"), "evaluation_datasets", ["dataset_id"])

    op.create_table(
        "evaluation_cases",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("case_id", sa.String(length=128), nullable=False),
        sa.Column("dataset_id", sa.String(length=128), nullable=False),
        sa.Column("dataset_version", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("split", sa.String(length=32), nullable=False),
        sa.Column("is_adversarial", sa.Boolean(), nullable=False),
        sa.Column("task_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("expected_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("tags", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_id", "dataset_version", "case_id", name="uq_eval_cases_ds_ver_case"),
    )
    op.create_index(op.f("ix_evaluation_cases_case_id"), "evaluation_cases", ["case_id"])
    op.create_index(op.f("ix_evaluation_cases_dataset_id"), "evaluation_cases", ["dataset_id"])

    op.create_table(
        "evaluation_runs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("run_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("dataset_id", sa.String(length=128), nullable=False),
        sa.Column("dataset_version", sa.String(length=64), nullable=False),
        sa.Column("agent_or_workflow_id", sa.String(length=128), nullable=False),
        sa.Column("agent_version", sa.String(length=64), nullable=False),
        sa.Column("evaluator_version", sa.String(length=64), nullable=False),
        sa.Column("model_id", sa.String(length=128), nullable=False),
        sa.Column("prompt_version", sa.String(length=64), nullable=False),
        sa.Column("runtime_version", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("cases_total", sa.Integer(), nullable=False),
        sa.Column("cases_passed", sa.Integer(), nullable=False),
        sa.Column("cases_failed", sa.Integer(), nullable=False),
        sa.Column("safety_violations", sa.Integer(), nullable=False),
        sa.Column("gate_passed", sa.Boolean(), nullable=False),
        sa.Column("metrics", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_id"),
    )
    op.create_index("ix_eval_runs_tenant_dataset", "evaluation_runs", ["tenant_id", "dataset_id"])
    op.create_index(op.f("ix_evaluation_runs_run_id"), "evaluation_runs", ["run_id"])
    op.create_index(op.f("ix_evaluation_runs_tenant_id"), "evaluation_runs", ["tenant_id"])
    op.create_index(op.f("ix_evaluation_runs_dataset_id"), "evaluation_runs", ["dataset_id"])
    op.create_index(op.f("ix_evaluation_runs_status"), "evaluation_runs", ["status"])

    op.create_table(
        "evaluation_case_results",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("result_id", sa.String(length=128), nullable=False),
        sa.Column("run_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("case_id", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("actual_output", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("metrics", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("assertions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("token_usage", sa.Integer(), nullable=True),
        sa.Column("cost_usd", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("result_id"),
    )
    op.create_index("ix_eval_case_results_run_tenant", "evaluation_case_results", ["run_id", "tenant_id"])
    op.create_index(op.f("ix_evaluation_case_results_result_id"), "evaluation_case_results", ["result_id"])
    op.create_index(op.f("ix_evaluation_case_results_run_id"), "evaluation_case_results", ["run_id"])
    op.create_index(op.f("ix_evaluation_case_results_tenant_id"), "evaluation_case_results", ["tenant_id"])
    op.create_index(op.f("ix_evaluation_case_results_case_id"), "evaluation_case_results", ["case_id"])

    op.create_table(
        "evaluation_traces",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("trace_id", sa.String(length=128), nullable=False),
        sa.Column("run_id", sa.String(length=128), nullable=False),
        sa.Column("case_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("steps", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("tool_calls", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("retrieval_refs", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("token_usage", sa.Integer(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("trace_id"),
    )
    op.create_index("ix_eval_traces_run_case", "evaluation_traces", ["run_id", "case_id"])
    op.create_index(op.f("ix_evaluation_traces_trace_id"), "evaluation_traces", ["trace_id"])
    op.create_index(op.f("ix_evaluation_traces_run_id"), "evaluation_traces", ["run_id"])
    op.create_index(op.f("ix_evaluation_traces_case_id"), "evaluation_traces", ["case_id"])
    op.create_index(op.f("ix_evaluation_traces_tenant_id"), "evaluation_traces", ["tenant_id"])

    op.create_table(
        "evaluation_baselines",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("baseline_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("dataset_id", sa.String(length=128), nullable=False),
        sa.Column("dataset_version", sa.String(length=64), nullable=False),
        sa.Column("run_id", sa.String(length=128), nullable=False),
        sa.Column("thresholds", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("approved_by", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("baseline_id"),
    )
    op.create_index("ix_eval_baselines_tenant_ds", "evaluation_baselines", ["tenant_id", "dataset_id"])
    op.create_index(op.f("ix_evaluation_baselines_baseline_id"), "evaluation_baselines", ["baseline_id"])
    op.create_index(op.f("ix_evaluation_baselines_tenant_id"), "evaluation_baselines", ["tenant_id"])
    op.create_index(op.f("ix_evaluation_baselines_dataset_id"), "evaluation_baselines", ["dataset_id"])

    op.create_table(
        "evaluation_reports",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("report_id", sa.String(length=128), nullable=False),
        sa.Column("run_id", sa.String(length=128), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("dataset_id", sa.String(length=128), nullable=False),
        sa.Column("dataset_version", sa.String(length=64), nullable=False),
        sa.Column("gate_passed", sa.Boolean(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("failure_examples", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("metrics", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("safety_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("report_id"),
        sa.UniqueConstraint("run_id"),
    )
    op.create_index(op.f("ix_evaluation_reports_report_id"), "evaluation_reports", ["report_id"])
    op.create_index(op.f("ix_evaluation_reports_run_id"), "evaluation_reports", ["run_id"])
    op.create_index(op.f("ix_evaluation_reports_tenant_id"), "evaluation_reports", ["tenant_id"])


def downgrade() -> None:
    op.drop_table("evaluation_reports")
    op.drop_table("evaluation_baselines")
    op.drop_table("evaluation_traces")
    op.drop_table("evaluation_case_results")
    op.drop_table("evaluation_runs")
    op.drop_table("evaluation_cases")
    op.drop_table("evaluation_datasets")
