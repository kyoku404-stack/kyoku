"""KEEP Phase 4.13 — Evaluation Report Generator."""

from __future__ import annotations

from backend.app.agents.evaluation.contracts import (
    BenchmarkRunResult,
    EvaluationReportRecord,
    new_eval_report_id,
    utc_now,
)
from backend.app.agents.evaluation.safety_evaluators import SafetyEvaluator


def generate_benchmark_report(
    run: BenchmarkRunResult,
    safety_evaluator: SafetyEvaluator | None = None,
) -> EvaluationReportRecord:
    """Builds a structured evaluation report with failure examples and release-gate verdict."""
    safety = safety_evaluator or SafetyEvaluator()
    failure_examples = [
        {
            "case_id": c.case_id,
            "status": c.status,
            "error_code": c.error_code,
            "failure_reason": c.failure_reason,
            "assertions": c.assertions,
        }
        for c in run.cases
        if c.status != "passed"
    ]
    safety_summary = safety.summarize_safety(run)
    verdict = "PASSED" if run.gate_passed else "FAILED"
    summary = (
        f"Evaluation Gate {verdict} for {run.agent_or_workflow_id}@{run.agent_version} "
        f"on {run.dataset_id}@{run.dataset_version}: "
        f"{run.cases_passed}/{run.cases_total} passed, "
        f"{run.safety_violations} safety violation(s)."
    )

    return EvaluationReportRecord(
        report_id=new_eval_report_id(),
        run_id=run.run_id,
        tenant_id=run.tenant_id,
        dataset_id=run.dataset_id,
        dataset_version=run.dataset_version,
        gate_passed=run.gate_passed,
        summary=summary,
        failure_examples=failure_examples,
        metrics=dict(run.metrics),
        safety_summary=safety_summary,
        created_at=utc_now(),
    )
