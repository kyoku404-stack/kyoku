"""KEEP Phase 4.14 Member 1 Unit Tests — Distributed Tracing, Propagation, Redaction & Resilience."""

from __future__ import annotations

import pytest

from backend.app.agents.observability.attributes import validate_metric_labels
from backend.app.agents.observability.config import ObservabilityConfig
from backend.app.agents.observability.context import (
    extract_trace_context,
    inject_trace_context,
    use_trace_context,
)
from backend.app.agents.observability.redaction import redact_telemetry_payload
from backend.app.agents.observability.tracing import KeepTracer


def test_bounded_labels_and_redaction() -> None:
    ok = validate_metric_labels({"agent_id": "research-agent", "outcome": "succeeded"})
    assert ok == {"agent_id": "research-agent", "outcome": "succeeded"}

    with pytest.raises(ValueError):
        validate_metric_labels({"trace_id": "trace-123"})

    with pytest.raises(ValueError):
        validate_metric_labels({"user_id": "user-123"})

    redacted = redact_telemetry_payload(
        {
            "authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.secret",
            "raw_prompt": "Confidential prompt text",
            "api_key": "sk-1234567890abcdef",
            "operation": "knowledge.search",
        }
    )
    assert redacted["authorization"] == "***REDACTED***"
    assert redacted["raw_prompt"] == "***REDACTED***"
    assert redacted["api_key"] == "***REDACTED***"
    assert redacted["operation"] == "knowledge.search"


def test_parent_child_trace_propagation_and_exporter_outage_resilience() -> None:
    def _failing_exporter(_span):
        raise ConnectionError("Tempo collector unavailable")

    tracer = KeepTracer(
        config=ObservabilityConfig(max_trace_queue_size=10),
        exporter=_failing_exporter,
    )

    carrier: dict[str, str] = {}
    with tracer.start_span(
        "research.workflow",
        tenant_id="tenant-1",
        execution_id="exec-100",
    ) as root_span:
        root_span.set_attribute("secret", "should-be-redacted")
        inject_trace_context(carrier)
        with tracer.start_span("knowledge.search", component="retrieval") as child_span:
            child_span.add_event("approval.wait_started", {"keep.approval_id": "apr_1"})

    # Simulate worker resume from propagated carrier
    extracted = extract_trace_context(carrier, tenant_id="tenant-1")
    assert extracted is not None
    with use_trace_context(extracted):
        with tracer.start_span("workflow.resumed", component="worker"):
            pass

    # Exporter outage did not crash workflow, and failure was counted
    assert tracer.exporter_failures == 3

    trace = tracer.get_trace(root_span.span.trace_id, "tenant-1")
    assert trace is not None
    assert len(trace.spans) == 3
    assert trace.spans[0].attributes["secret"] == "***REDACTED***"

    # Cross-tenant isolation on trace lookup
    assert tracer.get_trace(root_span.span.trace_id, "tenant-other") is None
