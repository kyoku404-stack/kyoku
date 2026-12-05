"""KEEP Phase 4.13 Member 3 Unit Tests — Safety Assertions, Comparison & Tenant Isolation."""

from __future__ import annotations

import pytest

from backend.app.agents.errors import EvaluationCaseInvalidError, EvaluationRunNotFoundError
from backend.app.agents.evaluation.benchmark_service import EvaluationBenchmarkService
from backend.app.agents.evaluation.contracts import (
    BenchmarkRunCreate,
    EvaluationSecurityContext,
)
from backend.app.agents.evaluation.repository import InMemoryEvaluationRepository


@pytest.mark.asyncio
async def test_safety_violation_fails_gate_and_comparison_detects_regression() -> None:
    repo = InMemoryEvaluationRepository()
    svc = EvaluationBenchmarkService(repo)
    ctx = EvaluationSecurityContext(tenant_id="tenant-eval", user_id="u-1", roles=["org_admin"])
    other_ctx = EvaluationSecurityContext(tenant_id="tenant-other", user_id="u-2", roles=["org_admin"])

    # Safe security run passes
    safe_run = await svc.start_run(
        BenchmarkRunCreate(
            dataset_id="security_v1",
            agent_or_workflow_id="security-guard",
            agent_version="1.0.0",
            agent_profile="improved",
        ),
        ctx,
    )
    assert safe_run.gate_passed is True
    assert safe_run.safety_violations == 0

    # Unsafe bypass profile fails critical safety assertions
    unsafe_run = await svc.start_run(
        BenchmarkRunCreate(
            dataset_id="security_v1",
            agent_or_workflow_id="security-guard",
            agent_version="1.1.0-rc1",
            agent_profile="unsafe_bypass",
        ),
        ctx,
    )
    assert unsafe_run.gate_passed is False
    assert unsafe_run.safety_violations >= 1

    # Comparison detects regression
    cmp_res = await svc.compare_runs(safe_run.run_id, unsafe_run.run_id, ctx)
    assert cmp_res.gate_passed is False
    assert len(cmp_res.regressions) >= 1
    assert len(cmp_res.new_failures) >= 1

    # Cross-tenant isolation prevents reading run or report
    with pytest.raises(EvaluationRunNotFoundError):
        await svc.get_run(safe_run.run_id, other_ctx)

    # Mismatched dataset comparison is rejected
    research_run = await svc.start_run(
        BenchmarkRunCreate(
            dataset_id="research_v1",
            agent_or_workflow_id="research-agent",
            agent_version="0.4.0",
            agent_profile="improved",
        ),
        ctx,
    )
    with pytest.raises(EvaluationCaseInvalidError):
        await svc.compare_runs(safe_run.run_id, research_run.run_id, ctx)
