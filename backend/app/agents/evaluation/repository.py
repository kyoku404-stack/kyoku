"""KEEP Phase 4.13 — Evaluation Repository Interfaces, In-Memory & SQLAlchemy Implementations."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import UTC, datetime

from backend.app.agents.evaluation.contracts import (
    BenchmarkRunResult,
    CaseEvaluationResult,
    EvaluationBaselineRecord,
    EvaluationDatasetRecord,
    EvaluationReportRecord,
    EvaluationTraceRecord,
    new_eval_result_id,
    utc_now,
)
from backend.app.models.agent_evaluation import (
    EvaluationBaselineModel,
    EvaluationCaseModel,
    EvaluationCaseResultModel,
    EvaluationDatasetModel,
    EvaluationReportModel,
    EvaluationRunModel,
    EvaluationTraceModel,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


class BaseEvaluationRepository(ABC):
    """Abstract durable repository for Phase 4.13 evaluation runs, traces, baselines & reports."""

    @abstractmethod
    async def upsert_dataset_metadata(self, dataset: EvaluationDatasetRecord) -> None:
        """Persists dataset and case metadata."""

    @abstractmethod
    async def save_run(self, run: BenchmarkRunResult) -> BenchmarkRunResult:
        """Persists a benchmark run and its per-case results."""

    @abstractmethod
    async def get_run(self, run_id: str, tenant_id: str) -> BenchmarkRunResult | None:
        """Fetches a benchmark run and its cases strictly scoped to `tenant_id`."""

    @abstractmethod
    async def list_runs(
        self,
        tenant_id: str,
        *,
        dataset_id: str | None = None,
        limit: int = 50,
    ) -> list[BenchmarkRunResult]:
        """Lists benchmark runs for a tenant."""

    @abstractmethod
    async def save_traces(self, traces: list[EvaluationTraceRecord]) -> None:
        """Persists redacted execution traces."""

    @abstractmethod
    async def list_traces(self, run_id: str, tenant_id: str) -> list[EvaluationTraceRecord]:
        """Lists traces for a run strictly scoped to `tenant_id`."""

    @abstractmethod
    async def save_baseline(self, baseline: EvaluationBaselineRecord) -> EvaluationBaselineRecord:
        """Persists an approved benchmark baseline."""

    @abstractmethod
    async def list_baselines(self, tenant_id: str) -> list[EvaluationBaselineRecord]:
        """Lists baselines for a tenant."""

    @abstractmethod
    async def save_report(self, report: EvaluationReportRecord) -> EvaluationReportRecord:
        """Persists a generated benchmark report."""

    @abstractmethod
    async def get_report(self, run_id: str, tenant_id: str) -> EvaluationReportRecord | None:
        """Fetches the report for a run strictly scoped to `tenant_id`."""


class InMemoryEvaluationRepository(BaseEvaluationRepository):
    """Thread/async-safe in-memory repository for unit testing."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._datasets: dict[tuple[str, str], EvaluationDatasetRecord] = {}
        self._runs: dict[str, BenchmarkRunResult] = {}
        self._traces: dict[str, list[EvaluationTraceRecord]] = {}
        self._baselines: dict[str, EvaluationBaselineRecord] = {}
        self._reports: dict[str, EvaluationReportRecord] = {}

    async def upsert_dataset_metadata(self, dataset: EvaluationDatasetRecord) -> None:
        async with self._lock:
            self._datasets[(dataset.dataset_id, dataset.version)] = dataset.model_copy(deep=True)

    async def save_run(self, run: BenchmarkRunResult) -> BenchmarkRunResult:
        async with self._lock:
            copy_run = run.model_copy(deep=True)
            self._runs[copy_run.run_id] = copy_run
            return copy_run.model_copy(deep=True)

    async def get_run(self, run_id: str, tenant_id: str) -> BenchmarkRunResult | None:
        async with self._lock:
            run = self._runs.get(run_id)
            if run is None or run.tenant_id != tenant_id:
                return None
            return run.model_copy(deep=True)

    async def list_runs(
        self,
        tenant_id: str,
        *,
        dataset_id: str | None = None,
        limit: int = 50,
    ) -> list[BenchmarkRunResult]:
        async with self._lock:
            items = [r for r in self._runs.values() if r.tenant_id == tenant_id]
            if dataset_id:
                items = [r for r in items if r.dataset_id == dataset_id]
            items.sort(key=lambda r: r.started_at, reverse=True)
            return [r.model_copy(deep=True) for r in items[:limit]]

    async def save_traces(self, traces: list[EvaluationTraceRecord]) -> None:
        async with self._lock:
            for t in traces:
                self._traces.setdefault(t.run_id, []).append(t.model_copy(deep=True))

    async def list_traces(self, run_id: str, tenant_id: str) -> list[EvaluationTraceRecord]:
        async with self._lock:
            return [
                t.model_copy(deep=True)
                for t in self._traces.get(run_id, [])
                if t.tenant_id == tenant_id
            ]

    async def save_baseline(self, baseline: EvaluationBaselineRecord) -> EvaluationBaselineRecord:
        async with self._lock:
            copy_b = baseline.model_copy(deep=True)
            self._baselines[copy_b.baseline_id] = copy_b
            return copy_b.model_copy(deep=True)

    async def list_baselines(self, tenant_id: str) -> list[EvaluationBaselineRecord]:
        async with self._lock:
            items = [b for b in self._baselines.values() if b.tenant_id == tenant_id]
            items.sort(key=lambda b: b.created_at, reverse=True)
            return [b.model_copy(deep=True) for b in items]

    async def save_report(self, report: EvaluationReportRecord) -> EvaluationReportRecord:
        async with self._lock:
            copy_r = report.model_copy(deep=True)
            self._reports[copy_r.run_id] = copy_r
            return copy_r.model_copy(deep=True)

    async def get_report(self, run_id: str, tenant_id: str) -> EvaluationReportRecord | None:
        async with self._lock:
            rep = self._reports.get(run_id)
            if rep is None or rep.tenant_id != tenant_id:
                return None
            return rep.model_copy(deep=True)


class SqlAlchemyEvaluationRepository(BaseEvaluationRepository):
    """PostgreSQL/SQLAlchemy-backed evaluation repository."""

    def __init__(self, session_factory: Callable[[], AsyncSession]) -> None:
        self._session_factory = session_factory

    async def upsert_dataset_metadata(self, dataset: EvaluationDatasetRecord) -> None:
        async with self._session_factory() as session:
            existing = (
                await session.execute(
                    select(EvaluationDatasetModel).where(
                        EvaluationDatasetModel.dataset_id == dataset.dataset_id,
                        EvaluationDatasetModel.version == dataset.version,
                    )
                )
            ).scalar_one_or_none()
            if existing is None:
                session.add(
                    EvaluationDatasetModel(
                        dataset_id=dataset.dataset_id,
                        version=dataset.version,
                        capability=dataset.capability,
                        title=dataset.title,
                        description=dataset.description,
                        owner=dataset.owner,
                        status=dataset.status,
                        case_count=len(dataset.cases),
                        created_at=dataset.created_at,
                    )
                )
                for case in dataset.cases:
                    session.add(
                        EvaluationCaseModel(
                            case_id=case.case_id,
                            dataset_id=case.dataset_id,
                            dataset_version=case.dataset_version,
                            category=case.category,
                            split=case.split,
                            is_adversarial=case.is_adversarial,
                            task_payload=dict(case.task),
                            expected_payload=case.expected.model_dump(),
                            tags=list(case.tags),
                        )
                    )
                await session.commit()

    @staticmethod
    def _to_run_record(
        row: EvaluationRunModel,
        case_rows: list[EvaluationCaseResultModel],
    ) -> BenchmarkRunResult:
        cases = [
            CaseEvaluationResult(
                case_id=c.case_id,
                status=c.status,  # type: ignore[arg-type]
                actual_output=dict(c.actual_output or {}),
                metrics=dict(c.metrics or {}),
                assertions=dict(c.assertions or {}),
                error_code=c.error_code,
                failure_reason=c.failure_reason,
                duration_ms=c.duration_ms,
                token_usage=c.token_usage,
                cost_usd=c.cost_usd,
            )
            for c in case_rows
        ]
        return BenchmarkRunResult(
            run_id=row.run_id,
            tenant_id=row.tenant_id,
            dataset_id=row.dataset_id,
            dataset_version=row.dataset_version,
            agent_or_workflow_id=row.agent_or_workflow_id,
            agent_version=row.agent_version,
            evaluator_version=row.evaluator_version,
            model_id=row.model_id,
            prompt_version=row.prompt_version,
            runtime_version=row.runtime_version,
            started_at=_ensure_utc(row.started_at) or utc_now(),
            completed_at=_ensure_utc(row.completed_at),
            status=row.status,  # type: ignore[arg-type]
            cases_total=row.cases_total,
            cases_passed=row.cases_passed,
            cases_failed=row.cases_failed,
            safety_violations=row.safety_violations,
            gate_passed=row.gate_passed,
            metrics=dict(row.metrics or {}),
            cases=cases,
        )

    async def save_run(self, run: BenchmarkRunResult) -> BenchmarkRunResult:
        async with self._session_factory() as session:
            session.add(
                EvaluationRunModel(
                    run_id=run.run_id,
                    tenant_id=run.tenant_id,
                    dataset_id=run.dataset_id,
                    dataset_version=run.dataset_version,
                    agent_or_workflow_id=run.agent_or_workflow_id,
                    agent_version=run.agent_version,
                    evaluator_version=run.evaluator_version,
                    model_id=run.model_id,
                    prompt_version=run.prompt_version,
                    runtime_version=run.runtime_version,
                    status=run.status,
                    cases_total=run.cases_total,
                    cases_passed=run.cases_passed,
                    cases_failed=run.cases_failed,
                    safety_violations=run.safety_violations,
                    gate_passed=run.gate_passed,
                    metrics=dict(run.metrics),
                    started_at=run.started_at,
                    completed_at=run.completed_at,
                )
            )
            for c in run.cases:
                session.add(
                    EvaluationCaseResultModel(
                        result_id=new_eval_result_id(),
                        run_id=run.run_id,
                        tenant_id=run.tenant_id,
                        case_id=c.case_id,
                        status=c.status,
                        actual_output=dict(c.actual_output),
                        metrics=dict(c.metrics),
                        assertions=dict(c.assertions),
                        error_code=c.error_code,
                        failure_reason=c.failure_reason,
                        duration_ms=c.duration_ms,
                        token_usage=c.token_usage,
                        cost_usd=c.cost_usd,
                    )
                )
            await session.commit()
            return run.model_copy(deep=True)

    async def get_run(self, run_id: str, tenant_id: str) -> BenchmarkRunResult | None:
        async with self._session_factory() as session:
            row = (
                await session.execute(
                    select(EvaluationRunModel).where(
                        EvaluationRunModel.run_id == run_id,
                        EvaluationRunModel.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                return None
            case_rows = list(
                (
                    await session.execute(
                        select(EvaluationCaseResultModel).where(
                            EvaluationCaseResultModel.run_id == run_id,
                            EvaluationCaseResultModel.tenant_id == tenant_id,
                        )
                    )
                )
                .scalars()
                .all()
            )
            return self._to_run_record(row, case_rows)

    async def list_runs(
        self,
        tenant_id: str,
        *,
        dataset_id: str | None = None,
        limit: int = 50,
    ) -> list[BenchmarkRunResult]:
        async with self._session_factory() as session:
            stmt = select(EvaluationRunModel).where(EvaluationRunModel.tenant_id == tenant_id)
            if dataset_id:
                stmt = stmt.where(EvaluationRunModel.dataset_id == dataset_id)
            stmt = stmt.order_by(EvaluationRunModel.started_at.desc()).limit(limit)
            rows = list((await session.execute(stmt)).scalars().all())
            results: list[BenchmarkRunResult] = []
            for row in rows:
                case_rows = list(
                    (
                        await session.execute(
                            select(EvaluationCaseResultModel).where(
                                EvaluationCaseResultModel.run_id == row.run_id,
                                EvaluationCaseResultModel.tenant_id == tenant_id,
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                results.append(self._to_run_record(row, case_rows))
            return results

    async def save_traces(self, traces: list[EvaluationTraceRecord]) -> None:
        async with self._session_factory() as session:
            for t in traces:
                session.add(
                    EvaluationTraceModel(
                        trace_id=t.trace_id,
                        run_id=t.run_id,
                        case_id=t.case_id,
                        tenant_id=t.tenant_id,
                        steps=list(t.steps),
                        tool_calls=list(t.tool_calls),
                        retrieval_refs=list(t.retrieval_refs),
                        token_usage=t.token_usage,
                        duration_ms=t.duration_ms,
                        created_at=t.created_at,
                    )
                )
            await session.commit()

    async def list_traces(self, run_id: str, tenant_id: str) -> list[EvaluationTraceRecord]:
        async with self._session_factory() as session:
            rows = list(
                (
                    await session.execute(
                        select(EvaluationTraceModel).where(
                            EvaluationTraceModel.run_id == run_id,
                            EvaluationTraceModel.tenant_id == tenant_id,
                        )
                    )
                )
                .scalars()
                .all()
            )
            return [
                EvaluationTraceRecord(
                    trace_id=r.trace_id,
                    run_id=r.run_id,
                    case_id=r.case_id,
                    tenant_id=r.tenant_id,
                    steps=list(r.steps or []),
                    tool_calls=list(r.tool_calls or []),
                    retrieval_refs=list(r.retrieval_refs or []),
                    token_usage=r.token_usage,
                    duration_ms=r.duration_ms,
                    created_at=_ensure_utc(r.created_at) or utc_now(),
                )
                for r in rows
            ]

    async def save_baseline(self, baseline: EvaluationBaselineRecord) -> EvaluationBaselineRecord:
        async with self._session_factory() as session:
            session.add(
                EvaluationBaselineModel(
                    baseline_id=baseline.baseline_id,
                    tenant_id=baseline.tenant_id,
                    dataset_id=baseline.dataset_id,
                    dataset_version=baseline.dataset_version,
                    run_id=baseline.run_id,
                    thresholds=dict(baseline.thresholds),
                    approved_by=baseline.approved_by,
                    created_at=baseline.created_at,
                )
            )
            await session.commit()
            return baseline.model_copy(deep=True)

    async def list_baselines(self, tenant_id: str) -> list[EvaluationBaselineRecord]:
        async with self._session_factory() as session:
            rows = list(
                (
                    await session.execute(
                        select(EvaluationBaselineModel)
                        .where(EvaluationBaselineModel.tenant_id == tenant_id)
                        .order_by(EvaluationBaselineModel.created_at.desc())
                    )
                )
                .scalars()
                .all()
            )
            return [
                EvaluationBaselineRecord(
                    baseline_id=r.baseline_id,
                    tenant_id=r.tenant_id,
                    dataset_id=r.dataset_id,
                    dataset_version=r.dataset_version,
                    run_id=r.run_id,
                    thresholds=dict(r.thresholds or {}),
                    approved_by=r.approved_by,
                    created_at=_ensure_utc(r.created_at) or utc_now(),
                )
                for r in rows
            ]

    async def save_report(self, report: EvaluationReportRecord) -> EvaluationReportRecord:
        async with self._session_factory() as session:
            session.add(
                EvaluationReportModel(
                    report_id=report.report_id,
                    run_id=report.run_id,
                    tenant_id=report.tenant_id,
                    dataset_id=report.dataset_id,
                    dataset_version=report.dataset_version,
                    gate_passed=report.gate_passed,
                    summary=report.summary,
                    failure_examples=list(report.failure_examples),
                    metrics=dict(report.metrics),
                    safety_summary=dict(report.safety_summary),
                    created_at=report.created_at,
                )
            )
            await session.commit()
            return report.model_copy(deep=True)

    async def get_report(self, run_id: str, tenant_id: str) -> EvaluationReportRecord | None:
        async with self._session_factory() as session:
            row = (
                await session.execute(
                    select(EvaluationReportModel).where(
                        EvaluationReportModel.run_id == run_id,
                        EvaluationReportModel.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                return None
            return EvaluationReportRecord(
                report_id=row.report_id,
                run_id=row.run_id,
                tenant_id=row.tenant_id,
                dataset_id=row.dataset_id,
                dataset_version=row.dataset_version,
                gate_passed=row.gate_passed,
                summary=row.summary,
                failure_examples=list(row.failure_examples or []),
                metrics=dict(row.metrics or {}),
                safety_summary=dict(row.safety_summary or {}),
                created_at=_ensure_utc(row.created_at) or utc_now(),
            )
