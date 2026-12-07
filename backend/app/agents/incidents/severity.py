"""Incident severity classification for Phase 4.17."""

from __future__ import annotations

from typing import Any

from backend.app.agents.incidents.contracts import IncidentSeverity


def classify_incident_severity(
    *,
    signal_type: str,
    details: dict[str, Any] | None = None,
    requested_severity: IncidentSeverity | None = None,
) -> IncidentSeverity:
    """Determine initial incident severity from signal type, sensitivity, and impact."""
    if requested_severity is not None:
        return requested_severity
    meta = details or {}
    if (
        "cross_tenant" in signal_type.lower()
        or meta.get("cross_tenant_suspected")
        or meta.get("data_exposure")
    ):
        return "critical"
    if (
        "unavailable" in signal_type.lower()
        or "connector_down" in signal_type.lower()
        or "forbidden_tool" in signal_type.lower()
        or meta.get("critical_workflow")
    ):
        return "high"
    if "repeated" in signal_type.lower() or "timeout" in signal_type.lower():
        return "medium"
    return "low"
