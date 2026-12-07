"""Mandatory release validation gate definitions."""

from __future__ import annotations

from backend.app.agents.release_validation.evaluation_adapter import (
    evaluate_benchmark_gate,
)
from backend.app.agents.release_validation.results import GateCheckOutcome
from backend.app.agents.release_validation.security_adapter import (
    evaluate_security_gate,
)


def run_mandatory_gates(
    *,
    unit_tests_passed: bool = True,
    evaluation_score: float = 0.90,
    evaluation_passed: bool = True,
    security_passed: bool = True,
    governance_passed: bool = True,
) -> list[GateCheckOutcome]:
    """Run all mandatory release gates; none can compensate for another's failure."""
    return [
        GateCheckOutcome(
            gate_name="unit_tests",
            passed=unit_tests_passed,
            details="Unit & contract test suite passed."
            if unit_tests_passed
            else "Unit test suite failed.",
        ),
        evaluate_benchmark_gate(
            evaluation_score=evaluation_score,
            evaluation_passed=evaluation_passed,
        ),
        evaluate_security_gate(security_passed=security_passed),
        GateCheckOutcome(
            gate_name="governance",
            passed=governance_passed,
            details="Phase 4.16 governance checks passed."
            if governance_passed
            else "Governance review gate failed.",
        ),
    ]
