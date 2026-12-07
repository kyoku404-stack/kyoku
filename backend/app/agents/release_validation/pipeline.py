"""Release Validation Pipeline orchestrating mandatory gates."""

from __future__ import annotations

from datetime import UTC, datetime

from backend.app.agents.release_validation.gates import run_mandatory_gates
from backend.app.agents.release_validation.results import ReleaseValidationResult


class ReleaseValidationPipeline:
    """Runs release validation checks and prevents promotion on any mandatory failure."""

    def validate(
        self,
        *,
        release_id: str,
        evaluation_run_id: str | None = None,
        unit_tests_passed: bool = True,
        evaluation_score: float = 0.90,
        evaluation_passed: bool = True,
        security_passed: bool = True,
        governance_passed: bool = True,
    ) -> ReleaseValidationResult:
        outcomes = run_mandatory_gates(
            unit_tests_passed=unit_tests_passed,
            evaluation_score=evaluation_score,
            evaluation_passed=evaluation_passed,
            security_passed=security_passed,
            governance_passed=governance_passed,
        )
        passed = tuple(o.gate_name for o in outcomes if o.passed)
        failed = tuple(o.gate_name for o in outcomes if not o.passed)
        status = "passed" if not failed else "failed"
        return ReleaseValidationResult(
            release_id=release_id,
            status=status,
            checks_passed=passed,
            checks_failed=failed,
            evaluation_run_id=evaluation_run_id,
            validated_at=datetime.now(UTC).isoformat(),
            check_outcomes=tuple(outcomes),
        )
