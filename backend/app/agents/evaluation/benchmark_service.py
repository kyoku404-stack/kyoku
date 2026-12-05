"""KEEP Phase 4.13 — High-Level Evaluation & Benchmarking Service."""

from __future__ import annotations

from backend.app.agents.errors import EvaluationRunNotFoundError
from backend.app.agents.evaluation.comparison import compare_benchmark_runs
from backend.app.agents.evaluation.contracts import (
    BenchmarkRunCreate,
    BenchmarkRunResult,
    CaseEvaluationResult,
    EvaluationBaselineRecord,
    EvaluationDatasetSummary,
    EvaluationReportRecord,
    EvaluationSecurityContext,
    MetricDefinition,
    RunComparisonResult,
    new_eval_baseline_id,
    utc_now,
)
from backend.app.agents.evaluation.dataset_registry import DatasetRegistry
from backend.app.agents.evaluation.metrics import SUPPORTED_METRICS
from backend.app.agents.evaluation.reporting import generate_benchmark_report
from backend.app.agents.evaluation.repository import BaseEvaluationRepository
from backend.app.agents.evaluation.runner import EvaluationRunner
from backend.app.agents.evaluation.safety_evaluators import SafetyEvaluator


class EvaluationBenchmarkService:
    """Unified KEEP Phase 4.13 evaluation, comparison, baseline, and reporting service."""

    def __init__(
        self,
        repository: BaseEvaluationRepository,
        registry: DatasetRegistry | None = None,
        runner: EvaluationRunner | None = None,
        safety_evaluator: SafetyEvaluator | None = None,
    ) -> None:
        self.repository = repository
        self.registry = registry or DatasetRegistry()
        self.runner = runner or EvaluationRunner(repository=repository, registry=self.registry)
        self.safety_evaluator = safety_evaluator or SafetyEvaluator()

    async def start_run(
        self,
        request: BenchmarkRunCreate,
        context: EvaluationSecurityContext,
    ) -> BenchmarkRunResult:
        self.safety_evaluator.authorize_run(context)
        run = await self.runner.run_benchmark(request, context)
        report = generate_benchmark_report(run, self.safety_evaluator)
        await self.repository.save_report(report)
        return run

    async def get_run(
        self,
        run_id: str,
        context: EvaluationSecurityContext,
    ) -> BenchmarkRunResult:
        run = await self.repository.get_run(run_id, context.tenant_id)
        if run is None:
            raise EvaluationRunNotFoundError(run_id)
        self.safety_evaluator.authorize_read(run.tenant_id, context)
        return run

    async def list_runs(
        self,
        context: EvaluationSecurityContext,
        *,
        dataset_id: str | None = None,
        limit: int = 50,
    ) -> list[BenchmarkRunResult]:
        return await self.repository.list_runs(context.tenant_id, dataset_id=dataset_id, limit=limit)

    async def get_run_cases(
        self,
        run_id: str,
        context: EvaluationSecurityContext,
    ) -> list[CaseEvaluationResult]:
        run = await self.get_run(run_id, context)
        return run.cases

    async def get_run_report(
        self,
        run_id: str,
        context: EvaluationSecurityContext,
    ) -> EvaluationReportRecord:
        run = await self.get_run(run_id, context)
        report = await self.repository.get_report(run_id, context.tenant_id)
        if report is not None:
            return report
        generated = generate_benchmark_report(run, self.safety_evaluator)
        return await self.repository.save_report(generated)

    async def compare_runs(
        self,
        baseline_run_id: str,
        candidate_run_id: str,
        context: EvaluationSecurityContext,
    ) -> RunComparisonResult:
        baseline = await self.get_run(baseline_run_id, context)
        candidate = await self.get_run(candidate_run_id, context)
        return compare_benchmark_runs(baseline, candidate)

    async def register_baseline(
        self,
        *,
        run_id: str,
        thresholds: dict[str, float],
        context: EvaluationSecurityContext,
    ) -> EvaluationBaselineRecord:
        run = await self.get_run(run_id, context)
        baseline = EvaluationBaselineRecord(
            baseline_id=new_eval_baseline_id(),
            tenant_id=context.tenant_id,
            dataset_id=run.dataset_id,
            dataset_version=run.dataset_version,
            run_id=run.run_id,
            thresholds=thresholds,
            approved_by=context.user_id,
            created_at=utc_now(),
        )
        return await self.repository.save_baseline(baseline)

    async def list_benchmarks(self, context: EvaluationSecurityContext) -> dict[str, object]:
        datasets = self.list_datasets()
        baselines = await self.repository.list_baselines(context.tenant_id)
        return {
            "datasets": [d.model_dump() for d in datasets],
            "baselines": [b.model_dump() for b in baselines],
        }

    def list_datasets(self) -> list[EvaluationDatasetSummary]:
        return self.registry.list_summaries()

    def list_metrics(self) -> list[MetricDefinition]:
        return list(SUPPORTED_METRICS)
