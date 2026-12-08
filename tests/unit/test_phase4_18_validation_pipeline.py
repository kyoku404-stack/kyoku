"""Unit tests for Phase 4.18 Member 2: Release validation gates & non-compensable checks."""

from __future__ import annotations

from backend.app.agents.release_validation import ReleaseValidationPipeline


def test_failed_security_gate_cannot_be_overridden_by_high_benchmark_score() -> None:
    pipeline = ReleaseValidationPipeline()
    result = pipeline.validate(
        release_id="research-agent-1.1.0",
        evaluation_run_id="eval_run_99",
        unit_tests_passed=True,
        evaluation_score=0.99,
        evaluation_passed=True,
        security_passed=False,
        governance_passed=True,
    )
    assert result.status == "failed"
    assert "security" in result.checks_failed
    assert "evaluation" in result.checks_passed


def test_all_gates_passing_produces_passed_validation() -> None:
    pipeline = ReleaseValidationPipeline()
    result = pipeline.validate(
        release_id="research-agent-1.0.0",
        evaluation_run_id="eval_run_100",
        unit_tests_passed=True,
        evaluation_score=0.94,
        evaluation_passed=True,
        security_passed=True,
        governance_passed=True,
    )
    assert result.status == "passed"
    assert result.checks_failed == ()
    assert set(result.checks_passed) == {"unit_tests", "evaluation", "security", "governance"}
