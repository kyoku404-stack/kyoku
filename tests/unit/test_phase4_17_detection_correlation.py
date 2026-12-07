"""Unit tests for Phase 4.17 Member 2: Signal ingestion, detection rules & adapters."""

from __future__ import annotations

import pytest

from backend.app.agents.incident_detection import (
    evaluate_signal,
    signal_from_evaluation_regression,
    signal_from_observability_alert,
    signal_from_security_alert,
    validate_signal,
)


def test_signal_adapters_and_rule_matching() -> None:
    obs_sig = signal_from_observability_alert(
        tenant_id="tenant-a",
        alert_id="a1",
        signal_type="connector_error_rate_high",
        resource_type="connector",
        resource_id="conn-rag-1",
        details={"shell_command": "rm -rf /", "error_rate": 0.92},
    )
    sanitized = validate_signal(obs_sig, expected_tenant_id="tenant-a")
    assert "shell_command" not in sanitized.details
    decision = evaluate_signal(sanitized)
    assert decision.category == "dependency"
    assert decision.severity == "high"
    assert decision.recommended_containment == "quarantine_connector"

    sec_sig = signal_from_security_alert(
        tenant_id="tenant-a",
        alert_id="s1",
        signal_type="cross_tenant_access_attempt",
        resource_type="workflow",
        resource_id="wf-research-1",
        details={"cross_tenant_suspected": True},
    )
    sec_decision = evaluate_signal(sec_sig)
    assert sec_decision.category == "security"
    assert sec_decision.severity == "critical"
    assert sec_decision.recommended_containment == "pause_workflow"

    eval_sig = signal_from_evaluation_regression(
        tenant_id="tenant-a",
        run_id="r1",
        resource_type="agent",
        resource_id="research-agent",
    )
    eval_decision = evaluate_signal(eval_sig)
    assert eval_decision.category == "quality"
    assert eval_decision.severity == "high"


def test_validate_signal_rejects_cross_tenant_spoofing() -> None:
    sig = signal_from_observability_alert(
        tenant_id="tenant-b",
        alert_id="a2",
        signal_type="timeout",
        resource_type="workflow",
        resource_id="wf-1",
    )
    with pytest.raises(PermissionError):
        validate_signal(sig, expected_tenant_id="tenant-a")
