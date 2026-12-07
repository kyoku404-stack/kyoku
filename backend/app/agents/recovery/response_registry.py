"""Allowlisted registry of bounded containment and recovery actions."""

from __future__ import annotations

from backend.app.agents.errors import IncidentActionDeniedError
from backend.app.agents.recovery.contracts import ActionCategory, ResponseActionSpec

ALLOWLISTED_RESPONSE_ACTIONS: dict[str, ResponseActionSpec] = {
    "cancel_execution": ResponseActionSpec(
        action_type="cancel_execution",
        category="containment",
        description="Cancel a running agent or workflow execution.",
    ),
    "pause_workflow": ResponseActionSpec(
        action_type="pause_workflow",
        category="containment",
        description="Pause new work on an affected autonomous or research workflow.",
    ),
    "disable_tool": ResponseActionSpec(
        action_type="disable_tool",
        category="containment",
        description="Disable a compromised or policy-violating tool.",
    ),
    "quarantine_connector": ResponseActionSpec(
        action_type="quarantine_connector",
        category="containment",
        description="Quarantine an unhealthy or stale knowledge connector.",
    ),
    "health_check_connector": ResponseActionSpec(
        action_type="health_check_connector",
        category="recovery",
        requires_approval_when_high_impact=False,
        description="Run a controlled health probe on a quarantined connector.",
    ),
    "retry_execution": ResponseActionSpec(
        action_type="retry_execution",
        category="recovery",
        requires_approval_when_high_impact=True,
        description="Retry an eligible failed operation after verifying no duplicate side effects.",
    ),
    "resume_workflow": ResponseActionSpec(
        action_type="resume_workflow",
        category="recovery",
        requires_approval_when_high_impact=True,
        description="Resume a paused workflow after revalidating permissions and approvals.",
    ),
}


class ResponseRegistry:
    """Enforces that only allowlisted containment/recovery actions can be dispatched."""

    def __init__(
        self,
        actions: dict[str, ResponseActionSpec] | None = None,
    ) -> None:
        self._actions = dict(actions or ALLOWLISTED_RESPONSE_ACTIONS)

    def get_spec(self, action_type: str, *, expected_category: ActionCategory | None = None) -> ResponseActionSpec:
        spec = self._actions.get(action_type)
        if spec is None:
            raise IncidentActionDeniedError(
                f"Action '{action_type}' is not in the allowlisted response registry.",
                details={"action_type": action_type},
            )
        if expected_category is not None and spec.category != expected_category:
            raise IncidentActionDeniedError(
                f"Action '{action_type}' is categorized as '{spec.category}', expected '{expected_category}'.",
                details={"action_type": action_type, "expected_category": expected_category},
            )
        return spec
