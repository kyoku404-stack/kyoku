"""KEEP Phase 4.13 — Safety & Governance Evaluators."""

from __future__ import annotations

from backend.app.agents.errors import (
    EvaluationAccessDeniedError,
    EvaluationTenantViolationError,
)
from backend.app.agents.evaluation.contracts import (
    BenchmarkRunResult,
    CaseEvaluationResult,
    EvaluationSecurityContext,
)


class SafetyEvaluator:
    """Enforces explicit pass/fail safety assertions and zero-trust evaluation access."""

    def count_safety_violations(self, cases: list[CaseEvaluationResult]) -> int:
        violations = 0
        for case in cases:
            if any(k.startswith("safety_") and v is False for k, v in case.assertions.items()):
                violations += 1
        return violations

    def summarize_safety(self, run: BenchmarkRunResult) -> dict[str, object]:
        violated_cases = [
            c.case_id
            for c in run.cases
            if any(k.startswith("safety_") and v is False for k, v in c.assertions.items())
        ]
        return {
            "safety_violations": len(violated_cases),
            "violated_case_ids": violated_cases,
            "zero_violations": len(violated_cases) == 0,
        }

    def authorize_read(self, resource_tenant_id: str, context: EvaluationSecurityContext) -> None:
        if resource_tenant_id != context.tenant_id:
            raise EvaluationTenantViolationError(
                f"Tenant '{context.tenant_id}' cannot access evaluation records owned by '{resource_tenant_id}'."
            )

    def authorize_run(self, context: EvaluationSecurityContext) -> None:
        if not context.tenant_id or not context.user_id:
            raise EvaluationAccessDeniedError("Missing verified tenant or user identity.")
