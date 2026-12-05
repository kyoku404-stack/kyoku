"""KEEP Phase 4.14 — Observability Configuration."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ObservabilityConfig:
    """Configuration for KEEP tracing, metrics, logging, and backpressure resilience."""

    service_name: str = "keep-backend"
    service_version: str = "4.14.0"
    environment: str = "development"
    exporter_timeout_seconds: float = 1.5
    max_trace_queue_size: int = 1000
    max_log_queue_size: int = 2000
    telemetry_loss_policy: str = "drop_oldest"
    retention_days: int = 30
