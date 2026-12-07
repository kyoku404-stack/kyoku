"""Unit tests for Phase 4.17 Member 3: Containment, recovery, idempotency & verification."""

from __future__ import annotations

import pytest

from backend.app.agents.errors import (
    IncidentActionDeniedError,
    IncidentDuplicateSideEffectError,
)
from backend.app.agents.recovery import (
    ResponseRegistry,
    evaluate_recovery_verification,
    execute_containment_handler,
    execute_recovery_handler,
)
from backend.app.agents.security.context import build_verified_context


def test_response_registry_blocks_arbitrary_unlisted_actions() -> None:
    registry = ResponseRegistry()
    spec = registry.get_spec("pause_workflow", expected_category="containment")
    assert spec.action_type == "pause_workflow"

    with pytest.raises(IncidentActionDeniedError):
        registry.get_spec("drop_all_tables")


def test_failed_cancellation_is_not_reported_as_contained() -> None:
    succeeded, outcome, err = execute_containment_handler(
        action_type="cancel_execution",
        target_type="execution",
        target_id="exec-1",
        parameters={"simulate_failure": True},
    )
    assert succeeded is False
    assert outcome["cancelled"] is False
    assert err is not None


def test_retry_blocks_duplicate_completed_external_side_effect() -> None:
    ctx = build_verified_context(
        tenant_id="tenant-a",
        principal_id="admin-1",
        principal_type="user",
        roles=("ORG_ADMIN",),
    )
    with pytest.raises(IncidentDuplicateSideEffectError):
        execute_recovery_handler(
            action_type="retry_execution",
            target_type="execution",
            target_id="exec-publish-1",
            security_context=ctx,
            parameters={
                "side_effect_key": "publish_q4_report",
                "completed_side_effects": ["publish_q4_report"],
            },
        )


def test_recovery_verification_checks() -> None:
    ok, _ = evaluate_recovery_verification(checks={"connector_healthy": True}, passed=True)
    assert ok is True

    bad, reason = evaluate_recovery_verification(
        checks={"connector_healthy": False}, passed=True
    )
    assert bad is False
    assert "connector_healthy" in reason
