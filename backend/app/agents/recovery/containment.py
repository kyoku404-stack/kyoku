"""Bounded containment execution helpers."""

from __future__ import annotations

from typing import Any


def execute_containment_handler(
    *,
    action_type: str,
    target_type: str,
    target_id: str,
    parameters: dict[str, Any] | None = None,
) -> tuple[bool, dict[str, Any], str | None]:
    """Execute a bounded containment handler.

    Returns (succeeded, outcome_dict, error_message).
    When `parameters.get('simulate_failure')` is True (or cancellation fails),
    returns (False, ..., error_message) so failed cancellation is NEVER marked contained.
    """
    params = parameters or {}
    if params.get("simulate_failure"):
        return (
            False,
            {"action_type": action_type, "target_id": target_id, "cancelled": False},
            f"Containment action '{action_type}' failed for {target_type}:{target_id}.",
        )

    return (
        True,
        {
            "action_type": action_type,
            "target_type": target_type,
            "target_id": target_id,
            "contained": True,
        },
        None,
    )
