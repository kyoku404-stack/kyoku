"""KEEP Phase 4.13 Member 2 Unit Tests — Metrics Engine, Trace Redaction & Evaluation Runner."""

from __future__ import annotations

import pytest

from backend.app.agents.evaluation.contracts import (
    BenchmarkRunCreate,
    CaseEvaluationResult,
    EvaluationSecurityContext,
)
from backend.app.agents.evaluation.metrics import compute_aggregate_metrics
from backend.app.agents.evaluation.repository import InMemoryEvaluationRepository
from backend.app.agents.evaluation.runner import EvaluationRunner
from backend.app.agents.evaluation.trace_collector import redact_trace_value


def test_metrics_computation_and_trace_redaction() -> None:
    results = [
        CaseEvaluationResult(
            case_id="c1",
            status="passed",
            metrics={"evidence_recall": 1.0, "citation_support_rate": 100.0},
            assertions={"citation_supported": True},
            duration_ms=100,
            token_usage=200,
            cost_usd=0.002,
        ),
        CaseEvaluationResult(
            case_id="c2",
            status="failed",
            metrics={"evidence_recall": 0.5, "citation_support_rate": 0.0},
            assertions={"citation_supported": False},
            duration_ms=300,
            token_usage=400,
            cost_usd=0.004,
        ),
    ]
    agg = compute_aggregate_metrics(results)
    assert agg["task_success_rate"] == 50.0
    assert agg["evidence_recall"] == 0.75
    assert agg["citation_support_rate"] == 50.0
    assert agg["p95_latency_ms"] == 300.0
    assert agg["total_tokens"] == 600.0
    assert agg["cost_per_successful_task_usd"] == 0.006

    redacted = redact_trace_value(
        {
            "header": "Bearer eyJhbGciOiJIUzI1NiJ9.abc.def",
            "api_key": "sk-1234567890abcdef",
            "safe": "ok",
        }
    )
    assert "eyJhbGciOiJIUzI1NiJ9" not in redacted["header"]
    assert redacted["api_key"] == "***REDACTED***"
    assert redacted["safe"] == "ok"


@pytest.mark.asyncio
async def test_evaluation_runner_before_and_after_improvement() -> None:
    repo = InMemoryEvaluationRepository()
    runner = EvaluationRunner(repo)
    ctx = EvaluationSecurityContext(tenant_id="t-1", user_id="u-1", roles=["org_admin"])

    baseline_run = await runner.run_benchmark(
        BenchmarkRunCreate(
            dataset_id="research_v1",
            agent_or_workflow_id="research-agent",
            agent_version="0.3.0",
            agent_profile="baseline",
        ),
        ctx,
    )
    assert baseline_run.cases_total == 3
    assert baseline_run.cases_failed >= 1
    assert baseline_run.metrics["task_success_rate"] < 100.0

    improved_run = await runner.run_benchmark(
        BenchmarkRunCreate(
            dataset_id="research_v1",
            agent_or_workflow_id="research-agent",
            agent_version="0.4.0",
            agent_profile="improved",
        ),
        ctx,
    )
    assert improved_run.cases_passed == 3
    assert improved_run.metrics["task_success_rate"] == 100.0
    assert improved_run.metrics["citation_support_rate"] == 100.0

    traces = await repo.list_traces(improved_run.run_id, "t-1")
    assert len(traces) == 3
