"""Phase 4.17 Agent Incident Management & Recovery core package."""

from backend.app.agents.incidents.contracts import (
    Incident,
    IncidentEvent,
    IncidentPostmortem,
    IncidentResourceLink,
    IncidentSeverity,
    IncidentStatus,
    IncidentVerification,
)
from backend.app.agents.incidents.correlation import (
    is_active_incident,
    matches_correlation,
)
from backend.app.agents.incidents.deduplication import compute_dedup_fingerprint
from backend.app.agents.incidents.lifecycle import (
    ALLOWED_INCIDENT_TRANSITIONS,
    validate_incident_transition,
)
from backend.app.agents.incidents.ownership import validate_owner_assignment
from backend.app.agents.incidents.repository import SqlAlchemyIncidentRepository
from backend.app.agents.incidents.service import IncidentManagementService
from backend.app.agents.incidents.severity import classify_incident_severity

__all__ = [
    "ALLOWED_INCIDENT_TRANSITIONS",
    "Incident",
    "IncidentEvent",
    "IncidentManagementService",
    "IncidentPostmortem",
    "IncidentResourceLink",
    "IncidentSeverity",
    "IncidentStatus",
    "IncidentVerification",
    "SqlAlchemyIncidentRepository",
    "classify_incident_severity",
    "compute_dedup_fingerprint",
    "is_active_incident",
    "matches_correlation",
    "validate_incident_transition",
    "validate_owner_assignment",
]
