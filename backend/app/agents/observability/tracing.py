"""KEEP Phase 4.14 — Distributed Tracing & Non-Blocking Telemetry Export."""

from __future__ import annotations

import collections
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

from backend.app.agents.observability.attributes import ATTR_TENANT_ID
from backend.app.agents.observability.config import ObservabilityConfig
from backend.app.agents.observability.context import (
    TraceContext,
    current_trace_context,
    new_span_id,
    new_trace_id,
    use_trace_context,
)
from backend.app.agents.observability.redaction import redact_telemetry_payload
from pydantic import BaseModel, Field


def _utc_now() -> datetime:
    return datetime.now(UTC)


class SpanEvent(BaseModel):
    """Timestamped event attached to a span (e.g., approval.wait_started, retry)."""

    name: str
    attributes: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=_utc_now)


class SpanRecord(BaseModel):
    """Sanitized distributed trace span."""

    trace_id: str
    span_id: str
    parent_span_id: str | None = None
    tenant_id: str
    service_name: str = "keep-backend"
    operation: str
    component: str = "runtime"
    status: str = "ok"
    duration_ms: int = 0
    attributes: dict[str, Any] = Field(default_factory=dict)
    events: list[SpanEvent] = Field(default_factory=list)
    error_category: str | None = None
    started_at: datetime = Field(default_factory=_utc_now)
    ended_at: datetime | None = None


class TraceRecord(BaseModel):
    """Aggregated distributed trace view for a tenant."""

    trace_id: str
    tenant_id: str
    root_operation: str
    status: str = "ok"
    total_duration_ms: int = 0
    spans: list[SpanRecord] = Field(default_factory=list)


class ActiveSpanHandle:
    """Mutable handle exposed inside `KeepTracer.start_span(...)`."""

    def __init__(self, span: SpanRecord, start_perf: float) -> None:
        self.span = span
        self._start_perf = start_perf

    def set_attribute(self, key: str, value: Any) -> None:
        self.span.attributes[key] = redact_telemetry_payload({key: value})[key]

    def add_event(self, name: str, attributes: dict[str, Any] | None = None) -> None:
        self.span.events.append(
            SpanEvent(
                name=name,
                attributes=redact_telemetry_payload(attributes or {}),
            )
        )

    def record_error(self, error_category: str, message: str) -> None:
        self.span.status = "error"
        self.span.error_category = error_category
        self.add_event("exception", {"error_category": error_category, "message": message})


class KeepTracer:
    """Thread-safe, non-blocking distributed tracer with bounded export backpressure."""

    def __init__(
        self,
        config: ObservabilityConfig | None = None,
        exporter: Callable[[SpanRecord], None] | None = None,
    ) -> None:
        self.config = config or ObservabilityConfig()
        self.exporter = exporter
        self._lock = threading.Lock()
        self._traces: dict[str, list[SpanRecord]] = {}
        self._trace_order: collections.deque[str] = collections.deque(
            maxlen=self.config.max_trace_queue_size
        )
        self.exporter_failures: int = 0
        self.dropped_traces: int = 0

    @contextmanager
    def start_span(
        self,
        operation: str,
        *,
        tenant_id: str | None = None,
        component: str = "runtime",
        attributes: dict[str, Any] | None = None,
        trace_id: str | None = None,
        parent_span_id: str | None = None,
        execution_id: str | None = None,
        workflow_execution_id: str | None = None,
    ) -> Iterator[ActiveSpanHandle]:
        """Opens a child or root span, propagates context, and exports non-blockingly on exit."""
        active_ctx = current_trace_context()
        resolved_trace_id = trace_id or (active_ctx.trace_id if active_ctx else new_trace_id())
        resolved_parent = parent_span_id or (active_ctx.span_id if active_ctx else None)
        resolved_tenant = tenant_id or (active_ctx.tenant_id if active_ctx else None) or "unknown"
        resolved_exec = execution_id or (active_ctx.execution_id if active_ctx else None)
        resolved_wf_exec = workflow_execution_id or (active_ctx.workflow_execution_id if active_ctx else None)

        span_id = new_span_id()
        safe_attrs = redact_telemetry_payload(attributes or {})
        safe_attrs[ATTR_TENANT_ID] = resolved_tenant
        if resolved_exec:
            safe_attrs.setdefault("keep.execution_id", resolved_exec)
        if resolved_wf_exec:
            safe_attrs.setdefault("keep.workflow_execution_id", resolved_wf_exec)

        span = SpanRecord(
            trace_id=resolved_trace_id,
            span_id=span_id,
            parent_span_id=resolved_parent,
            tenant_id=resolved_tenant,
            service_name=self.config.service_name,
            operation=operation,
            component=component,
            attributes=safe_attrs,
        )
        handle = ActiveSpanHandle(span, time.perf_counter())
        new_ctx = TraceContext(
            trace_id=resolved_trace_id,
            span_id=span_id,
            tenant_id=resolved_tenant,
            execution_id=resolved_exec,
            workflow_execution_id=resolved_wf_exec,
        )

        try:
            with use_trace_context(new_ctx):
                yield handle
        except Exception as exc:
            handle.record_error(type(exc).__name__, str(exc))
            raise
        finally:
            span.ended_at = _utc_now()
            span.duration_ms = max(1, int((time.perf_counter() - handle._start_perf) * 1000))
            self._record_span(span)

    def _record_span(self, span: SpanRecord) -> None:
        with self._lock:
            if span.trace_id not in self._traces:
                if len(self._trace_order) == self._trace_order.maxlen:
                    evicted = self._trace_order.popleft()
                    self._traces.pop(evicted, None)
                    self.dropped_traces += 1
                self._trace_order.append(span.trace_id)
                self._traces[span.trace_id] = []
            self._traces[span.trace_id].append(span)

        if self.exporter is not None:
            try:
                self.exporter(span)
            except Exception:  # noqa: BLE001 - Telemetry outage must NEVER crash KEEP execution
                with self._lock:
                    self.exporter_failures += 1

    def get_trace(self, trace_id: str, tenant_id: str) -> TraceRecord | None:
        with self._lock:
            spans = [s.model_copy(deep=True) for s in self._traces.get(trace_id, []) if s.tenant_id == tenant_id]
        if not spans:
            return None
        spans.sort(key=lambda s: (s.started_at, 0 if s.parent_span_id is None else 1))
        root = next((s for s in spans if s.parent_span_id is None), spans[0])
        has_error = any(s.status == "error" for s in spans)
        return TraceRecord(
            trace_id=trace_id,
            tenant_id=tenant_id,
            root_operation=root.operation,
            status="error" if has_error else "ok",
            total_duration_ms=max(s.duration_ms for s in spans),
            spans=spans,
        )

    def list_traces(self, tenant_id: str, limit: int = 50) -> list[TraceRecord]:
        with self._lock:
            trace_ids = list(self._traces.keys())
        records: list[TraceRecord] = []
        for tid in reversed(trace_ids):
            rec = self.get_trace(tid, tenant_id)
            if rec is not None:
                records.append(rec)
                if len(records) >= limit:
                    break
        return records
