"""KEEP Phase 4.14 — Agent Monitoring & Observability SQLAlchemy ORM Models."""

from __future__ import annotations

import datetime

from backend.app.db.base import Base, UUIDPrimaryKeyMixin
from sqlalchemy import DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column


def _utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


class ExecutionDiagnosticModel(Base, UUIDPrimaryKeyMixin):
    """Lightweight durable link connecting KEEP execution/workflow IDs to distributed trace IDs."""

    __tablename__ = "execution_diagnostics"
    __table_args__ = (
        Index("ix_exec_diag_tenant_exec", "tenant_id", "execution_id"),
        Index("ix_exec_diag_tenant_trace", "tenant_id", "trace_id"),
    )

    diagnostic_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    execution_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    workflow_execution_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    agent_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    trace_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    service_version: Mapped[str] = mapped_column(String(64), default="4.14.0", nullable=False)
    started_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    completed_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    token_usage: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), default="running", index=True, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
