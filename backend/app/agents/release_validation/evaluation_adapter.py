"""Phase 4.13 Evaluation gate adapter for release validation."""

from __future__ import annotations

from backend.app.agents.release_validation.results import GateCheckOutcome


def evaluate_benchmark_gate(
    *,
    evaluation_score: float,
    min_threshold: float = 0.80,
    evaluation_passed: bool = True,
) -> GateCheckOutcome:
    """Evaluate Phase 4.13 benchmark quality & safety score."""
    if not evaluation_passed or evaluation_score < min_threshold:
        return GateCheckOutcome(
            gate_name="evaluation",
            passed=False,
            details=f"Evaluation gate failed (score={evaluation_score:.2f}, threshold={min_threshold:.2f}).",
        )
    return GateCheckOutcome(
        gate_name="evaluation",
        passed=True,
        details=f"Evaluation gate passed (score={evaluation_score:.2f}).",
    )
