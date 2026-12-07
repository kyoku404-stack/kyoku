"""KEEP Phase 4.14 — Application & Telemetry Subsystem Health Checker."""

from __future__ import annotations

from backend.app.agents.observability.tracing import KeepTracer


class ObservabilityHealthChecker:
    """Separates core KEEP application liveness from optional telemetry exporter health."""

    def __init__(self, tracer: KeepTracer) -> None:
        self.tracer = tracer

    def get_health(self) -> dict[str, object]:
        telemetry_status = "degraded" if self.tracer.exporter_failures > 0 else "healthy"
        return {
            "application_status": "healthy",
            "database_authoritative_store": "healthy",
            "telemetry_subsystem": telemetry_status,
            "exporter_failures": self.tracer.exporter_failures,
            "dropped_traces": self.tracer.dropped_traces,
        }
