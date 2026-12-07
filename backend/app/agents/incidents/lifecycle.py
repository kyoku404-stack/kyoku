"""Incident lifecycle state machine for Phase 4.17."""

from __future__ import annotations

from backend.app.agents.errors import IncidentInvalidTransitionError
from backend.app.agents.incidents.contracts import IncidentStatus

ALLOWED_INCIDENT_TRANSITIONS: dict[IncidentStatus, frozenset[IncidentStatus]] = {
    "open": frozenset({"investigating", "contained", "recovering", "monitoring", "resolved"}),
    "investigating": frozenset({"contained", "recovering", "monitoring", "resolved"}),
    "contained": frozenset({"investigating", "recovering", "monitoring", "resolved"}),
    "recovering": frozenset({"contained", "monitoring", "resolved"}),
    "monitoring": frozenset({"investigating", "contained", "recovering", "resolved"}),
    "resolved": frozenset({"closed", "investigating"}),
    "closed": frozenset(),
}


def validate_incident_transition(
    current_status: IncidentStatus,
    target_status: IncidentStatus,
) -> None:
    """Ensure incident lifecycle transition is permitted."""
    if current_status == target_status:
        return
    allowed = ALLOWED_INCIDENT_TRANSITIONS.get(current_status, frozenset())
    if target_status not in allowed:
        raise IncidentInvalidTransitionError(current_status, target_status)
