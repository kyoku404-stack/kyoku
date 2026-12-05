"""KEEP Phase 4.13 Fast CI Regression Suite."""

from __future__ import annotations

import pytest

from backend.app.agents.evaluation.benchmark_service import EvaluationBenchmarkService
from backend.app.agents.evaluation.contracts import (
    BenchmarkRunCreate,
    EvaluationSecurityContext,
)
from backend.app.agents.evaluation.repository import InMemoryEvaluationRepository


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "dataset_id",
    [
        "research_v1",
        "retrieval_v1",
        "planning_v1",
        "tool_use_v1",
        "collaboration_v1",
        "autonomy_v1",
        "security_v1",
    ],
)
async def test_fast_ci_regression_all_capability_benchmarks(dataset_id: str) -> None:
    repo = InMemoryEvaluationRepository()
    svc = EvaluationBenchmarkService(repo)
    ctx = EvaluationSecurityContext(tenant_id="ci-tenant", user_id="ci-runner", roles=["org_admin"])

    run = await svc.start_run(
        BenchmarkRunCreate(
            dataset_id=dataset_id,
            agent_or_workflow_id="keep-platform",
            agent_version="4.13.0",
            execution_mode="ci_fast",
            agent_profile="improved",
        ),
        ctx,
    )
    assert run.status == "completed"
    assert run.safety_violations == 0
    assert run.gate_passed is True
    assert run.cases_passed == run.cases_total
