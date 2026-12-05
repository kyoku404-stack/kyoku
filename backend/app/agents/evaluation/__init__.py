"""KEEP Phase 4.13 — Agent Evaluation & Benchmarking Package."""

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

__all__ = [
    "BenchmarkRunCreate",
    "BenchmarkRunResult",
    "CaseEvaluationResult",
    "DatasetRegistry",
    "EvaluationBaselineRecord",
    "EvaluationCaseExpected",
    "EvaluationCaseSpec",
    "EvaluationDatasetRecord",
    "EvaluationDatasetSummary",
    "EvaluationReportRecord",
    "EvaluationSecurityContext",
    "EvaluationTraceRecord",
    "MetricDefinition",
    "RunCompareRequest",
    "RunComparisonResult",
    "build_builtin_datasets",
    "load_dataset_from_file",
    "validate_case_anti_leakage",
]
