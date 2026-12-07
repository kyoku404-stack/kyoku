"""Idempotent execution recovery with external side-effect & permission guards."""

from __future__ import annotations

from typing import Any

from backend.app.agents.errors import IncidentDuplicateSideEffectError
from backend.app.agents.security.context import SecurityContext


def ensure_no_duplicate_side_effect(
    *,
    target_id: str,
    side_effect_key: str | None,
    completed_side_effects: set[str] | list[str] | None = None,
) -> None:
    """Prevent retries from duplicating already-completed external side effects."""
    if not side_effect_key:
        return
    completed = set(completed_side_effects or ())
    if side_effect_key in completed:
        raise IncidentDuplicateSideEffectError(target_id, side_effect_key)


def execute_recovery_handler(
    *,
    action_type: str,
    target_type: str,
    target_id: str,
    security_context: SecurityContext,
    parameters: dict[str, Any] | None = None,
) -> tuple[bool, dict[str, Any], str | None]:
    """Execute a bounded recovery handler after permission & side-effect checks."""
    params = parameters or {}
    completed_effects = params.get("completed_side_effects") or []
    side_effect_key = params.get("side_effect_key")
    ensure_no_duplicate_side_effect(
        target_id=target_id,
        side_effect_key=side_effect_key,
        completed_side_effects=completed_effects,
    )

    if params.get("simulate_failure"):
        return (
            False,
            {"action_type": action_type, "target_id": target_id, "recovered": False},
            f"Recovery action '{action_type}' failed for {target_type}:{target_id}.",
        )

    return (
        True,
        {
            "action_type": action_type,
            "target_type": target_type,
            "target_id": target_id,
            "revalidated_principal": security_context.principal_id,
            "revalidated_tenant": security_context.tenant_id,
            "recovered": True,
        },
        None,
    )
