"""KEEP Phase 4.14 Member 2 Unit Tests — Agent Observability Metrics & Diagnostics Repo."""

from __future__ import annotations

import pytest

from backend.app.agents.observability.metrics import AgentObservabilityMetrics
from backend.app.agents.observability.repository import (
    ExecutionDiagnosticRecord,
    InMemoryObservabilityRepository,
)


def test_agent_observability_metrics_and_bounded_labels() -> None:
    metrics = AgentObservabilityMetrics()
    metrics.record_workflow_execution(
        tenant_id="t-1",
        workflow_id="research-workflow",
        outcome="succeeded",
        duration_ms=150.0,
        tokens=320,
    )
    metrics.record_workflow_execution(
        tenant_id="t-1",
        workflow_id="research-workflow",
        outcome="failed",
        duration_ms=450.0,
        tokens=180,
    )
    metrics.record_agent_execution(
        tenant_id="t-1",
        agent_id="research-agent",
        outcome="succeeded",
        duration_ms=120.0,
        retries=1,
    )
    metrics.record_tool_call(tool_id="knowledge.search", outcome="succeeded")
    metrics.record_tokens(model_id="gemini-2.5", usage_type="completion", count=500)
    metrics.record_dependency_error(dependency="vector_store", error_category="TimeoutError")

    overview = metrics.get_overview("t-1")
    assert overview["total_executions"] == 2
    assert overview["failed_executions"] == 1
    assert overview["error_rate_percent"] == 50.0
    assert overview["p95_latency_ms"] == 450.0
    assert overview["total_tokens"] == 500
    assert overview["total_retries"] == 1

    agent_stats = metrics.get_agent_metrics("t-1", "research-agent")
    assert agent_stats["total_executions"] == 1
    assert agent_stats["retries"] == 1


@pytest.mark.asyncio
async def test_observability_diagnostics_repository_tenant_isolation() -> None:
    repo = InMemoryObservabilityRepository()
    rec = ExecutionDiagnosticRecord(
        tenant_id="t-1",
        execution_id="exec-1",
        workflow_execution_id="wf-1",
        agent_id="research-agent",
        trace_id="trace-1",
        duration_ms=220,
        outcome="succeeded",
    )
    await repo.upsert_diagnostic(rec)

    fetched = await repo.get_by_execution_id("exec-1", "t-1")
    assert fetched is not None
    assert fetched.trace_id == "trace-1"
    assert await repo.get_by_execution_id("exec-1", "t-other") is None
