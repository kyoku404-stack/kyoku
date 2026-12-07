"""Phase 4.15 Security gate adapter for release validation."""

from __future__ import annotations

from backend.app.agents.release_validation.results import GateCheckOutcome


def evaluate_security_gate(*, security_passed: bool = True, reason: str = "") -> GateCheckOutcome:
    """Evaluate Phase 4.15 security & permission compliance checks."""
    if not security_passed:
        return GateCheckOutcome(
            gate_name="security",
            passed=False,
            details=reason or "Security policy or threat check failed.",
        )
    return GateCheckOutcome(
        gate_name="security",
        passed=True,
        details="Phase 4.15 security gate passed.",
    )
