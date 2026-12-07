"""Signal validation & sanitization before incident ingestion."""

from __future__ import annotations

from typing import Any

from backend.app.agents.incident_detection.contracts import IncidentSignal

ALLOWED_SIGNAL_SOURCES: frozenset[str] = frozenset(
    {"observability", "security", "evaluation", "workflow", "manual"}
)


def sanitize_signal_details(details: dict[str, Any] | None) -> dict[str, Any]:
    """Strip any untrusted executable-command keys from external diagnostic payloads."""
    if not details:
        return {}
    blocked_keys = {"shell_command", "exec_cmd", "override_auth", "bypass_security"}
    return {k: v for k, v in details.items() if k not in blocked_keys}


def validate_signal(signal: IncidentSignal, *, expected_tenant_id: str) -> IncidentSignal:
    """Validate signal source, tenant ownership, and required fields."""
    if signal.tenant_id != expected_tenant_id:
        raise PermissionError("Signal tenant_id does not match authenticated caller tenant.")
    if signal.source.lower() not in ALLOWED_SIGNAL_SOURCES:
        raise ValueError(f"Unsupported incident signal source '{signal.source}'.")
    if not signal.signal_type.strip() or not signal.resource_id.strip():
        raise ValueError("Signal must include non-empty signal_type and resource_id.")
    return IncidentSignal(
        signal_id=signal.signal_id,
        tenant_id=signal.tenant_id,
        source=signal.source.lower(),
        signal_type=signal.signal_type.strip(),
        resource_type=signal.resource_type.strip(),
        resource_id=signal.resource_id.strip(),
        correlation_id=signal.correlation_id,
        occurred_at=signal.occurred_at,
        details=sanitize_signal_details(signal.details),
    )
