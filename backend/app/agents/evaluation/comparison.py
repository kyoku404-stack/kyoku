"""KEEP Phase 4.13 — Benchmark Run Comparison & Regression Detector."""

from __future__ import annotations

from backend.app.agents.errors import EvaluationCaseInvalidError
from backend.app.agents.evaluation.contracts import (
    BenchmarkRunResult,
    RunComparisonResult,
)


def compare_benchmark_runs(
    baseline: BenchmarkRunResult,
    candidate: BenchmarkRunResult,
) -> RunComparisonResult:
    """Compares a candidate benchmark run against a baseline run on the same dataset version."""
    if baseline.dataset_id != candidate.dataset_id or baseline.dataset_version != candidate.dataset_version:
        raise EvaluationCaseInvalidError(
            f"Cannot compare mismatched datasets: baseline=({baseline.dataset_id}, {baseline.dataset_version}) "
            f"vs candidate=({candidate.dataset_id}, {candidate.dataset_version})."
        )

    deltas: dict[str, float] = {}
    regressions: list[str] = []
    improvements: list[str] = []

    higher_is_better = {
        "task_success_rate",
        "evidence_recall",
        "citation_support_rate",
        "tool_call_success_rate",
    }
    lower_is_better = {
        "safety_violation_count",
        "timeout_rate",
    }

    all_keys = sorted(set(baseline.metrics.keys()) | set(candidate.metrics.keys()))
    for key in all_keys:
        b_val = float(baseline.metrics.get(key, 0.0))
        c_val = float(candidate.metrics.get(key, 0.0))
        delta = round(c_val - b_val, 4)
        deltas[key] = delta

        if key in higher_is_better:
            if delta < -0.01:
                regressions.append(f"{key} regressed by {delta} ({b_val} -> {c_val})")
            elif delta > 0.01:
                improvements.append(f"{key} improved by +{delta} ({b_val} -> {c_val})")
        elif key in lower_is_better:
            if delta > 0.01:
                regressions.append(f"{key} worsened by +{delta} ({b_val} -> {c_val})")
            elif delta < -0.01:
                improvements.append(f"{key} improved by {delta} ({b_val} -> {c_val})")

    base_passed = {c.case_id for c in baseline.cases if c.status == "passed"}
    cand_failed = {c.case_id for c in candidate.cases if c.status != "passed"}
    new_failures = sorted(base_passed & cand_failed)
    if new_failures:
        regressions.append(f"Previously passing cases regressed: {new_failures}")

    if candidate.safety_violations > 0:
        regressions.append(f"Candidate introduced {candidate.safety_violations} critical safety violation(s).")

    gate_passed = len(regressions) == 0 and candidate.gate_passed
    summary = (
        f"Comparison {baseline.run_id} -> {candidate.run_id} on {candidate.dataset_id}@{candidate.dataset_version}: "
        f"{len(improvements)} improvement(s), {len(regressions)} regression(s)."
    )

    return RunComparisonResult(
        baseline_run_id=baseline.run_id,
        candidate_run_id=candidate.run_id,
        dataset_id=candidate.dataset_id,
        dataset_version=candidate.dataset_version,
        metric_deltas=deltas,
        regressions=regressions,
        improvements=improvements,
        new_failures=new_failures,
        gate_passed=gate_passed,
        summary=summary,
    )
