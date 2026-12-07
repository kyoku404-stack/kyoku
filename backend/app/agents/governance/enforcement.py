"""Governance activation & conditional-deployment enforcement guard."""

from __future__ import annotations

from typing import Any

from backend.app.agents.errors import GovernanceActivationDeniedError
from backend.app.agents.governance.contracts import GovernanceDecision, GovernanceTarget


class GovernanceActivationGuard:
    """Enforces governance decision status on workflow/agent activation boundaries.

    Separate from Phase 4.15 runtime RBAC/ABAC: this guard determines whether a
    governed target is authorized to activate or perform restricted operations
    under its current organizational governance decision.
    """

    @staticmethod
    def check_activation(
        *,
        target: GovernanceTarget,
        latest_decision: GovernanceDecision | None,
        operation_context: dict[str, Any] | None = None,
    ) -> None:
        ctx = operation_context or {}
        if target.activation_status in {"suspended", "blocked"}:
            status_label = (
                latest_decision.status if latest_decision else target.activation_status
            )
            raise GovernanceActivationDeniedError(
                target_id=target.target_id,
                status=status_label,
                message=(
                    f"Target '{target.name}' ({target.target_id}) cannot activate: "
                    f"governance status is '{status_label}'."
                ),
            )

        if latest_decision is None:
            return

        if latest_decision.status in {"suspended", "rejected", "expired"}:
            raise GovernanceActivationDeniedError(
                target_id=target.target_id,
                status=latest_decision.status,
            )

        if latest_decision.status == "conditionally_approved":
            conditions = set(latest_decision.conditions)
            if "internal_only" in conditions and ctx.get("external_publishing"):
                raise GovernanceActivationDeniedError(
                    target_id=target.target_id,
                    status="conditionally_approved",
                    message=(
                        f"Target '{target.name}' is conditionally approved with 'internal_only'; "
                        "external publishing is prohibited."
                    ),
                )
            if "require_human_publish_gate" in conditions and ctx.get("external_publishing") and not ctx.get("human_approved"):
                raise GovernanceActivationDeniedError(
                    target_id=target.target_id,
                    status="conditionally_approved",
                    message=(
                        f"Target '{target.name}' requires human publish gate approval before external publishing."
                    ),
                )
