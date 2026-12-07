"""Adapter converting Phase 4.14 observability alerts into IncidentSignal."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.incident_detection.contracts import IncidentSignal


def signal_from_observability_alert(
    *,
    tenant_id: str,
    alert_id: str,
    signal_type: str,
    resource_type: str,
    resource_id: str,
    correlation_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> IncidentSignal:
    """Normalize a Phase 4.14 observability alert into a validated IncidentSignal."""
    return IncidentSignal(
        signal_id=f"sig_obs_{alert_id or uuid.uuid4().hex[:8]}",
        tenant_id=tenant_id,
        source="observability",
        signal_type=signal_type,
        resource_type=resource_type,
        resource_id=resource_id,
        correlation_id=correlation_id,
        occurred_at=datetime.now(UTC).isoformat(),
        details=dict(details or {}),
    )
