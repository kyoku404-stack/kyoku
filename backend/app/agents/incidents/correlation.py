"""Incident signal correlation helpers for Phase 4.17."""

from __future__ import annotations

from backend.app.agents.incidents.contracts import Incident


def is_active_incident(incident: Incident) -> bool:
    """Return True if an incident can still receive correlated/deduplicated signals."""
    return incident.status not in {"resolved", "closed"}


def matches_correlation(
    incident: Incident,
    *,
    tenant_id: str,
    fingerprint: str,
    correlation_id: str | None,
) -> bool:
    """Determine if a signal correlates with an active incident in the same tenant."""
    if incident.tenant_id != tenant_id or not is_active_incident(incident):
        return False
    if incident.fingerprint and incident.fingerprint == fingerprint:
        return True
    return bool(
        correlation_id and incident.correlation_id and incident.correlation_id == correlation_id
    )
