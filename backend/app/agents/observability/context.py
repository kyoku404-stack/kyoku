"""KEEP Phase 4.14 — Async & Worker Trace Context Propagation."""

from __future__ import annotations

import contextvars
import uuid
from collections.abc import Iterator
from contextlib import contextmanager

from pydantic import BaseModel


def new_trace_id() -> str:
    return f"trace-{uuid.uuid4().hex[:16]}"


def new_span_id() -> str:
    return f"span-{uuid.uuid4().hex[:12]}"


class TraceContext(BaseModel):
    """Propagatable trace context across FastAPI, async tasks, and background workers."""

    trace_id: str
    span_id: str
    tenant_id: str | None = None
    execution_id: str | None = None
    workflow_execution_id: str | None = None


_CURRENT_TRACE_CTX: contextvars.ContextVar[TraceContext | None] = contextvars.ContextVar(
    "keep_current_trace_context",
    default=None,
)


def current_trace_context() -> TraceContext | None:
    return _CURRENT_TRACE_CTX.get()


def inject_trace_context(carrier: dict[str, str]) -> dict[str, str]:
    """Injects current trace context into a carrier dict (e.g. queued job or HTTP headers)."""
    ctx = _CURRENT_TRACE_CTX.get()
    if ctx is not None:
        carrier["traceparent"] = f"00-{ctx.trace_id}-{ctx.span_id}-01"
        carrier["x-keep-trace-id"] = ctx.trace_id
        carrier["x-keep-span-id"] = ctx.span_id
        if ctx.execution_id:
            carrier["x-keep-execution-id"] = ctx.execution_id
        if ctx.workflow_execution_id:
            carrier["x-keep-workflow-execution-id"] = ctx.workflow_execution_id
    return carrier


def extract_trace_context(carrier: dict[str, str], *, tenant_id: str | None = None) -> TraceContext | None:
    """Extracts propagated trace context from a worker/queue/header carrier."""
    trace_id = carrier.get("x-keep-trace-id")
    span_id = carrier.get("x-keep-span-id")
    if not trace_id and "traceparent" in carrier:
        parts = carrier["traceparent"].split("-")
        if len(parts) >= 3:
            trace_id = parts[1]
            span_id = parts[2]
    if not trace_id:
        return None
    return TraceContext(
        trace_id=trace_id,
        span_id=span_id or new_span_id(),
        tenant_id=tenant_id,
        execution_id=carrier.get("x-keep-execution-id"),
        workflow_execution_id=carrier.get("x-keep-workflow-execution-id"),
    )


@contextmanager
def use_trace_context(ctx: TraceContext | None) -> Iterator[TraceContext | None]:
    """Activates `ctx` in the current async/thread context and restores on exit."""
    token = _CURRENT_TRACE_CTX.set(ctx)
    try:
        yield ctx
    finally:
        _CURRENT_TRACE_CTX.reset(token)
