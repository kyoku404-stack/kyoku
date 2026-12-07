"""KEEP Phase 4.14 Member 3 Unit Tests — Correlated JSON Logs, Alert Deduplication & Health."""

from __future__ import annotations

import json

from backend.app.agents.observability.alerts import AlertRuleEngine, AlertThresholds
from backend.app.agents.observability.health import ObservabilityHealthChecker
from backend.app.agents.observability.logging_config import CorrelatedJsonLogger
from backend.app.agents.observability.tracing import KeepTracer


def test_correlated_json_logging_and_redaction() -> None:
    logger = CorrelatedJsonLogger()
    ev = logger.log(
        "tool_execution_failed",
        tenant_id="tenant-1",
        severity="ERROR",
        component="tool_executor",
        execution_id="exec-77",
        trace_id="trace-77",
        error_code="TIMEOUT",
        outcome="failed",
        details={"authorization": "Bearer secret-jwt", "raw_prompt": "secret prompt", "tool": "search"},
    )
    parsed = json.loads(ev.to_json())
    assert parsed["event_name"] == "tool_execution_failed"
    assert parsed["trace_id"] == "trace-77"
    assert parsed["execution_id"] == "exec-77"
    assert parsed["details"]["authorization"] == "***REDACTED***"
    assert parsed["details"]["raw_prompt"] == "***REDACTED***"
    assert parsed["details"]["tool"] == "search"

    # Cross-tenant isolation on log lookup
    assert len(logger.list_for_execution("exec-77", "tenant-1")) == 1
    assert len(logger.list_for_execution("exec-77", "tenant-2")) == 0


def test_alert_deduplication_and_health_separation() -> None:
    engine = AlertRuleEngine(
        AlertThresholds(
            max_error_rate_percent=10.0,
            max_p95_latency_ms=500.0,
            max_retries_per_window=2,
        )
    )
    a1 = engine.evaluate(
        tenant_id="tenant-1",
        error_rate_percent=25.0,
        p95_latency_ms=800.0,
        total_retries=3,
        latest_trace_id="trace-1",
        latest_execution_id="exec-1",
    )
    assert len(a1) == 3

    # Re-evaluating same failing condition deduplicates active alerts instead of flooding
    engine.evaluate(
        tenant_id="tenant-1",
        error_rate_percent=30.0,
        p95_latency_ms=900.0,
        total_retries=4,
        latest_trace_id="trace-2",
        latest_execution_id="exec-2",
    )
    alerts = engine.list_alerts("tenant-1")
    assert len(alerts) == 3
    assert all(a.occurrence_count == 2 for a in alerts)

    # Telemetry outage keeps core KEEP application_status healthy
    tracer = KeepTracer(exporter=lambda _s: (_ for _ in ()).throw(RuntimeError("collector down")))
    with tracer.start_span("test.op", tenant_id="tenant-1"):
        pass
    health = ObservabilityHealthChecker(tracer).get_health()
    assert health["application_status"] == "healthy"
    assert health["telemetry_subsystem"] == "degraded"
    assert health["exporter_failures"] == 1
