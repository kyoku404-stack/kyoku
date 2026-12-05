"""KEEP Phase 4.13 — Agent Evaluation & Benchmarking SQLAlchemy ORM Models."""

from __future__ import annotations

import datetime
from typing import Any

from backend.app.db.base import Base, UUIDPrimaryKeyMixin
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column


def _utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


class EvaluationDatasetModel(Base, UUIDPrimaryKeyMixin):
    """Versioned benchmark dataset metadata."""

    __tablename__ = "evaluation_datasets"
    __table_args__ = (
        UniqueConstraint("dataset_id", "version", name="uq_eval_datasets_id_version"),
    )

    dataset_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    capability: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    owner: Mapped[str] = mapped_column(String(128), default="keep-eval-team", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    case_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class EvaluationCaseModel(Base, UUIDPrimaryKeyMixin):
    """Individual benchmark case with isolated task & expected payloads."""

    __tablename__ = "evaluation_cases"
    __table_args__ = (
        UniqueConstraint("dataset_id", "dataset_version", "case_id", name="uq_eval_cases_ds_ver_case"),
    )

    case_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    dataset_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    split: Mapped[str] = mapped_column(String(32), default="held_out", nullable=False)
    is_adversarial: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    task_payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    expected_payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)


class EvaluationRunModel(Base, UUIDPrimaryKeyMixin):
    """Durable evaluation run with full version provenance and aggregate metrics."""

    __tablename__ = "evaluation_runs"
    __table_args__ = (
        Index("ix_eval_runs_tenant_dataset", "tenant_id", "dataset_id"),
    )

    run_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    dataset_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(64), nullable=False)
    agent_or_workflow_id: Mapped[str] = mapped_column(String(128), nullable=False)
    agent_version: Mapped[str] = mapped_column(String(64), nullable=False)
    evaluator_version: Mapped[str] = mapped_column(String(64), default="1.0.0", nullable=False)
    model_id: Mapped[str] = mapped_column(String(128), default="keep-deterministic-eval", nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(64), default="v1", nullable=False)
    runtime_version: Mapped[str] = mapped_column(String(64), default="4.13.0", nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    cases_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cases_passed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cases_failed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    safety_violations: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    gate_passed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metrics: Mapped[dict[str, float]] = mapped_column(JSONB, default=dict, nullable=False)
    started_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    completed_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class EvaluationCaseResultModel(Base, UUIDPrimaryKeyMixin):
    """Per-case evaluation outcome, assertions, and metrics."""

    __tablename__ = "evaluation_case_results"
    __table_args__ = (
        Index("ix_eval_case_results_run_tenant", "run_id", "tenant_id"),
    )

    result_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    case_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    actual_output: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    metrics: Mapped[dict[str, float]] = mapped_column(JSONB, default=dict, nullable=False)
    assertions: Mapped[dict[str, bool]] = mapped_column(JSONB, default=dict, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    token_usage: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


class EvaluationTraceModel(Base, UUIDPrimaryKeyMixin):
    """Redacted execution trace captured during evaluation."""

    __tablename__ = "evaluation_traces"
    __table_args__ = (
        Index("ix_eval_traces_run_case", "run_id", "case_id"),
    )

    trace_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    case_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    steps: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    tool_calls: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    retrieval_refs: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    token_usage: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class EvaluationBaselineModel(Base, UUIDPrimaryKeyMixin):
    """Approved benchmark baseline and release thresholds."""

    __tablename__ = "evaluation_baselines"
    __table_args__ = (
        Index("ix_eval_baselines_tenant_ds", "tenant_id", "dataset_id"),
    )

    baseline_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    dataset_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(64), nullable=False)
    run_id: Mapped[str] = mapped_column(String(128), nullable=False)
    thresholds: Mapped[dict[str, float]] = mapped_column(JSONB, default=dict, nullable=False)
    approved_by: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class EvaluationReportModel(Base, UUIDPrimaryKeyMixin):
    """Persisted benchmark evaluation report."""

    __tablename__ = "evaluation_reports"

    report_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    dataset_id: Mapped[str] = mapped_column(String(128), nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(64), nullable=False)
    gate_passed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    failure_examples: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    metrics: Mapped[dict[str, float]] = mapped_column(JSONB, default=dict, nullable=False)
    safety_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
