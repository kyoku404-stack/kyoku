"""KEEP Phase 4.13 — Agent Evaluation & Benchmarking Package."""

from backend.app.agents.evaluation.benchmark_service import EvaluationBenchmarkService
from backend.app.agents.evaluation.comparison import compare_benchmark_runs
from backend.app.agents.evaluation.contracts import (
    BenchmarkRunCreate,
    BenchmarkRunResult,
    CaseEvaluationResult,
    EvaluationBaselineRecord,
    EvaluationCaseExpected,
    EvaluationCaseSpec,
    EvaluationDatasetRecord,
    EvaluationDatasetSummary,
    EvaluationReportRecord,
    EvaluationSecurityContext,
    EvaluationTraceRecord,
    MetricDefinition,
    RunCompareRequest,
    RunComparisonResult,
)
from backend.app.agents.evaluation.dataset_loader import (
    build_builtin_datasets,
    load_dataset_from_file,
    validate_case_anti_leakage,
)
from backend.app.agents.evaluation.dataset_registry import DatasetRegistry
from backend.app.agents.evaluation.metrics import (
    SUPPORTED_METRICS,
    compute_aggregate_metrics,
)
from backend.app.agents.evaluation.quality_evaluators import (
    evaluate_citation_and_evidence,
    evaluate_planning_budget,
    evaluate_tool_selection,
)
from backend.app.agents.evaluation.reporting import generate_benchmark_report
from backend.app.agents.evaluation.repository import (
    BaseEvaluationRepository,
    InMemoryEvaluationRepository,
    SqlAlchemyEvaluationRepository,
)
from backend.app.agents.evaluation.runner import EvaluationRunner
from backend.app.agents.evaluation.safety_evaluators import SafetyEvaluator
from backend.app.agents.evaluation.trace_collector import (
    TraceCollector,
    redact_trace_value,
)

__all__ = [
    "SUPPORTED_METRICS",
    "BaseEvaluationRepository",
    "BenchmarkRunCreate",
    "BenchmarkRunResult",
    "CaseEvaluationResult",
    "DatasetRegistry",
    "EvaluationBaselineRecord",
    "EvaluationBenchmarkService",
    "EvaluationCaseExpected",
    "EvaluationCaseSpec",
    "EvaluationDatasetRecord",
    "EvaluationDatasetSummary",
    "EvaluationReportRecord",
    "EvaluationRunner",
    "EvaluationSecurityContext",
    "EvaluationTraceRecord",
    "InMemoryEvaluationRepository",
    "MetricDefinition",
    "RunCompareRequest",
    "RunComparisonResult",
    "SafetyEvaluator",
    "SqlAlchemyEvaluationRepository",
    "TraceCollector",
    "build_builtin_datasets",
    "compare_benchmark_runs",
    "compute_aggregate_metrics",
    "evaluate_citation_and_evidence",
    "evaluate_planning_budget",
    "evaluate_tool_selection",
    "generate_benchmark_report",
    "load_dataset_from_file",
    "redact_trace_value",
    "validate_case_anti_leakage",
]
