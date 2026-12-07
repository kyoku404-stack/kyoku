"""Adapter converting Phase 4.13 evaluation regressions into IncidentSignal."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.incident_detection.contracts import IncidentSignal


def signal_from_evaluation_regression(
    *,
    tenant_id: str,
    run_id: str,
    resource_type: str,
    resource_id: str,
    correlation_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> IncidentSignal:
    """Normalize a Phase 4.13 evaluation regression into a validated IncidentSignal."""
    return IncidentSignal(
        signal_id=f"sig_eval_{run_id or uuid.uuid4().hex[:8]}",
        tenant_id=tenant_id,
        source="evaluation",
        signal_type="evaluation_regression",
        resource_type=resource_type,
        resource_id=resource_id,
        correlation_id=correlation_id,
        occurred_at=datetime.now(UTC).isoformat(),
        details=dict(details or {}),
    )
