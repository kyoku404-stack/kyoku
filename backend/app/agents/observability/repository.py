"""KEEP Phase 4.14 — Execution Diagnostics Repository."""

from __future__ import annotations

import asyncio
import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import UTC, datetime

from backend.app.models.agent_observability import ExecutionDiagnosticModel
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def new_diagnostic_id() -> str:
    return f"diag_{uuid.uuid4().hex[:16]}"


class ExecutionDiagnosticRecord(BaseModel):
    """Durable link between KEEP execution IDs and distributed trace telemetry."""

    diagnostic_id: str = Field(default_factory=new_diagnostic_id)
    tenant_id: str
    execution_id: str
    workflow_execution_id: str | None = None
    agent_id: str | None = None
    trace_id: str
    service_version: str = "4.14.0"
    started_at: datetime = Field(default_factory=_utc_now)
    completed_at: datetime | None = None
    duration_ms: int = 0
    retry_count: int = 0
    token_usage: int = 0
    outcome: str = "running"
    error_code: str | None = None


class BaseObservabilityRepository(ABC):
    """Abstract repository for execution diagnostics."""

    @abstractmethod
    async def upsert_diagnostic(self, record: ExecutionDiagnosticRecord) -> ExecutionDiagnosticRecord:
        """Creates or updates an execution diagnostic link."""

    @abstractmethod
    async def get_by_execution_id(
        self,
        execution_id: str,
        tenant_id: str,
    ) -> ExecutionDiagnosticRecord | None:
        """Fetches diagnostic record strictly scoped to `tenant_id`."""

    @abstractmethod
    async def list_diagnostics(
        self,
        tenant_id: str,
        *,
        outcome: str | None = None,
        limit: int = 50,
    ) -> list[ExecutionDiagnosticRecord]:
        """Lists execution diagnostics for a tenant."""


class InMemoryObservabilityRepository(BaseObservabilityRepository):
    """Async-safe in-memory repository for unit tests."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._items: dict[tuple[str, str], ExecutionDiagnosticRecord] = {}

    async def upsert_diagnostic(self, record: ExecutionDiagnosticRecord) -> ExecutionDiagnosticRecord:
        async with self._lock:
            copy_rec = record.model_copy(deep=True)
            self._items[(copy_rec.tenant_id, copy_rec.execution_id)] = copy_rec
            return copy_rec.model_copy(deep=True)

    async def get_by_execution_id(
        self,
        execution_id: str,
        tenant_id: str,
    ) -> ExecutionDiagnosticRecord | None:
        async with self._lock:
            rec = self._items.get((tenant_id, execution_id))
            return rec.model_copy(deep=True) if rec else None

    async def list_diagnostics(
        self,
        tenant_id: str,
        *,
        outcome: str | None = None,
        limit: int = 50,
    ) -> list[ExecutionDiagnosticRecord]:
        async with self._lock:
            items = [r for (tid, _), r in self._items.items() if tid == tenant_id]
            if outcome:
                items = [r for r in items if r.outcome == outcome]
            items.sort(key=lambda r: r.started_at, reverse=True)
            return [r.model_copy(deep=True) for r in items[:limit]]


class SqlAlchemyObservabilityRepository(BaseObservabilityRepository):
    """PostgreSQL/SQLAlchemy repository for `execution_diagnostics`."""

    def __init__(self, session_factory: Callable[[], AsyncSession]) -> None:
        self._session_factory = session_factory

    @staticmethod
    def _to_record(row: ExecutionDiagnosticModel) -> ExecutionDiagnosticRecord:
        return ExecutionDiagnosticRecord(
            diagnostic_id=row.diagnostic_id,
            tenant_id=row.tenant_id,
            execution_id=row.execution_id,
            workflow_execution_id=row.workflow_execution_id,
            agent_id=row.agent_id,
            trace_id=row.trace_id,
            service_version=row.service_version,
            started_at=_ensure_utc(row.started_at) or _utc_now(),
            completed_at=_ensure_utc(row.completed_at),
            duration_ms=row.duration_ms,
            retry_count=row.retry_count,
            token_usage=row.token_usage,
            outcome=row.outcome,
            error_code=row.error_code,
        )

    async def upsert_diagnostic(self, record: ExecutionDiagnosticRecord) -> ExecutionDiagnosticRecord:
        async with self._session_factory() as session:
            existing = (
                await session.execute(
                    select(ExecutionDiagnosticModel).where(
                        ExecutionDiagnosticModel.tenant_id == record.tenant_id,
                        ExecutionDiagnosticModel.execution_id == record.execution_id,
                    )
                )
            ).scalar_one_or_none()
            if existing is None:
                row = ExecutionDiagnosticModel(
                    diagnostic_id=record.diagnostic_id,
                    tenant_id=record.tenant_id,
                    execution_id=record.execution_id,
                    workflow_execution_id=record.workflow_execution_id,
                    agent_id=record.agent_id,
                    trace_id=record.trace_id,
                    service_version=record.service_version,
                    started_at=record.started_at,
                    completed_at=record.completed_at,
                    duration_ms=record.duration_ms,
                    retry_count=record.retry_count,
                    token_usage=record.token_usage,
                    outcome=record.outcome,
                    error_code=record.error_code,
                )
                session.add(row)
                await session.commit()
                await session.refresh(row)
                return self._to_record(row)

            existing.trace_id = record.trace_id
            existing.completed_at = record.completed_at
            existing.duration_ms = record.duration_ms
            existing.retry_count = record.retry_count
            existing.token_usage = record.token_usage
            existing.outcome = record.outcome
            existing.error_code = record.error_code
            await session.commit()
            await session.refresh(existing)
            return self._to_record(existing)

    async def get_by_execution_id(
        self,
        execution_id: str,
        tenant_id: str,
    ) -> ExecutionDiagnosticRecord | None:
        async with self._session_factory() as session:
            row = (
                await session.execute(
                    select(ExecutionDiagnosticModel).where(
                        ExecutionDiagnosticModel.execution_id == execution_id,
                        ExecutionDiagnosticModel.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            return self._to_record(row) if row else None

    async def list_diagnostics(
        self,
        tenant_id: str,
        *,
        outcome: str | None = None,
        limit: int = 50,
    ) -> list[ExecutionDiagnosticRecord]:
        async with self._session_factory() as session:
            stmt = select(ExecutionDiagnosticModel).where(ExecutionDiagnosticModel.tenant_id == tenant_id)
            if outcome:
                stmt = stmt.where(ExecutionDiagnosticModel.outcome == outcome)
            stmt = stmt.order_by(ExecutionDiagnosticModel.started_at.desc()).limit(limit)
            rows = list((await session.execute(stmt)).scalars().all())
            return [self._to_record(r) for r in rows]
