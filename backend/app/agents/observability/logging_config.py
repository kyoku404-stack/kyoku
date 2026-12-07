"""KEEP Phase 4.14 — Correlated Structured JSON Logging."""

from __future__ import annotations

import collections
import json
import threading
import uuid
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.observability.context import current_trace_context
from backend.app.agents.observability.redaction import redact_telemetry_payload
from pydantic import BaseModel, Field


def _utc_now() -> datetime:
    return datetime.now(UTC)


def new_log_id() -> str:
    return f"log_{uuid.uuid4().hex[:16]}"


class StructuredLogEvent(BaseModel):
    """Canonical correlated structured log event."""

    log_id: str = Field(default_factory=new_log_id)
    timestamp: datetime = Field(default_factory=_utc_now)
    severity: str = "INFO"
    event_name: str
    component: str = "runtime"
    tenant_id: str
    trace_id: str | None = None
    span_id: str | None = None
    execution_id: str | None = None
    workflow_execution_id: str | None = None
    error_code: str | None = None
    outcome: str | None = None
    service_version: str = "4.14.0"
    details: dict[str, Any] = Field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(self.model_dump(mode="json"), separators=(",", ":"))


class CorrelatedJsonLogger:
    """Thread-safe bounded structured JSON logger correlated with KEEP execution & trace IDs."""

    def __init__(self, max_events: int = 2000) -> None:
        self._lock = threading.Lock()
        self._events: collections.deque[StructuredLogEvent] = collections.deque(maxlen=max_events)

    def log(
        self,
        event_name: str,
        *,
        tenant_id: str,
        severity: str = "INFO",
        component: str = "runtime",
        execution_id: str | None = None,
        workflow_execution_id: str | None = None,
        trace_id: str | None = None,
        span_id: str | None = None,
        error_code: str | None = None,
        outcome: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> StructuredLogEvent:
        ctx = current_trace_context()
        ev = StructuredLogEvent(
            severity=severity.upper(),
            event_name=event_name,
            component=component,
            tenant_id=tenant_id,
            trace_id=trace_id or (ctx.trace_id if ctx else None),
            span_id=span_id or (ctx.span_id if ctx else None),
            execution_id=execution_id or (ctx.execution_id if ctx else None),
            workflow_execution_id=workflow_execution_id or (ctx.workflow_execution_id if ctx else None),
            error_code=error_code,
            outcome=outcome,
            details=redact_telemetry_payload(details or {}),
        )
        with self._lock:
            self._events.append(ev)
        return ev

    def list_for_execution(
        self,
        execution_id: str,
        tenant_id: str,
        *,
        limit: int = 100,
    ) -> list[StructuredLogEvent]:
        with self._lock:
            items = [
                e.model_copy(deep=True)
                for e in self._events
                if e.tenant_id == tenant_id
                and (e.execution_id == execution_id or e.workflow_execution_id == execution_id)
            ]
        return items[-limit:]
