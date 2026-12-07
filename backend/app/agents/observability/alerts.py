"""KEEP Phase 4.14 — Calibrated Alert Rule Engine & Deduplication."""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field


def _utc_now() -> datetime:
    return datetime.now(UTC)


def new_alert_id() -> str:
    return f"alrt_{uuid.uuid4().hex[:16]}"


@dataclass(frozen=True)
class AlertThresholds:
    """Calibrated operational alert thresholds."""

    max_error_rate_percent: float = 20.0
    max_p95_latency_ms: float = 5000.0
    max_retries_per_window: int = 5
    max_pending_approvals: int = 25
    max_exporter_failures: int = 3


class AlertRecord(BaseModel):
    """Deduplicated operational alert with trace/execution investigation context."""

    alert_id: str = Field(default_factory=new_alert_id)
    tenant_id: str
    rule_id: str
    severity: Literal["warning", "critical"] = "warning"
    title: str
    message: str
    suggested_action: str
    trace_id: str | None = None
    execution_id: str | None = None
    status: Literal["active", "resolved"] = "active"
    occurrence_count: int = 1
    created_at: datetime = Field(default_factory=_utc_now)
    updated_at: datetime = Field(default_factory=_utc_now)


class AlertRuleEngine:
    """Evaluates operational metrics and emits deduplicated alerts."""

    def __init__(self, thresholds: AlertThresholds | None = None) -> None:
        self.thresholds = thresholds or AlertThresholds()
        self._lock = threading.Lock()
        self._alerts: dict[tuple[str, str], AlertRecord] = {}

    def _emit_or_dedup(
        self,
        *,
        tenant_id: str,
        rule_id: str,
        severity: Literal["warning", "critical"],
        title: str,
        message: str,
        suggested_action: str,
        trace_id: str | None = None,
        execution_id: str | None = None,
    ) -> AlertRecord:
        with self._lock:
            key = (tenant_id, rule_id)
            existing = self._alerts.get(key)
            if existing is not None and existing.status == "active":
                existing.occurrence_count += 1
                existing.message = message
                existing.trace_id = trace_id or existing.trace_id
                existing.execution_id = execution_id or existing.execution_id
                existing.updated_at = _utc_now()
                return existing.model_copy(deep=True)

            rec = AlertRecord(
                tenant_id=tenant_id,
                rule_id=rule_id,
                severity=severity,
                title=title,
                message=message,
                suggested_action=suggested_action,
                trace_id=trace_id,
                execution_id=execution_id,
            )
            self._alerts[key] = rec
            return rec.model_copy(deep=True)

    def evaluate(
        self,
        *,
        tenant_id: str,
        error_rate_percent: float,
        p95_latency_ms: float,
        total_retries: int,
        exporter_failures: int = 0,
        pending_approvals: int = 0,
        latest_trace_id: str | None = None,
        latest_execution_id: str | None = None,
    ) -> list[AlertRecord]:
        fired: list[AlertRecord] = []
        if error_rate_percent > self.thresholds.max_error_rate_percent:
            fired.append(
                self._emit_or_dedup(
                    tenant_id=tenant_id,
                    rule_id="workflow_failure_spike",
                    severity="critical",
                    title="Workflow Failure Rate Spike",
                    message=f"Error rate {error_rate_percent:.1f}% exceeded threshold {self.thresholds.max_error_rate_percent:.1f}%.",
                    suggested_action="Inspect correlated traces and recent agent/tool releases.",
                    trace_id=latest_trace_id,
                    execution_id=latest_execution_id,
                )
            )
        if p95_latency_ms > self.thresholds.max_p95_latency_ms:
            fired.append(
                self._emit_or_dedup(
                    tenant_id=tenant_id,
                    rule_id="high_latency",
                    severity="warning",
                    title="High Workflow p95 Latency",
                    message=f"p95 latency {p95_latency_ms:.1f}ms exceeded {self.thresholds.max_p95_latency_ms:.1f}ms.",
                    suggested_action="Inspect slowest child spans and external dependency latencies.",
                    trace_id=latest_trace_id,
                    execution_id=latest_execution_id,
                )
            )
        if total_retries > self.thresholds.max_retries_per_window:
            fired.append(
                self._emit_or_dedup(
                    tenant_id=tenant_id,
                    rule_id="repeated_retries",
                    severity="warning",
                    title="Repeated Agent/Tool Retries",
                    message=f"Retry count {total_retries} exceeded {self.thresholds.max_retries_per_window}.",
                    suggested_action="Inspect dependency errors and retry policy.",
                    trace_id=latest_trace_id,
                    execution_id=latest_execution_id,
                )
            )
        if pending_approvals > self.thresholds.max_pending_approvals:
            fired.append(
                self._emit_or_dedup(
                    tenant_id=tenant_id,
                    rule_id="approval_backlog",
                    severity="warning",
                    title="HITL Approval Backlog",
                    message=f"{pending_approvals} pending approvals exceed threshold {self.thresholds.max_pending_approvals}.",
                    suggested_action="Notify authorized approval reviewers.",
                )
            )
        if exporter_failures >= self.thresholds.max_exporter_failures:
            fired.append(
                self._emit_or_dedup(
                    tenant_id=tenant_id,
                    rule_id="telemetry_exporter_failure",
                    severity="warning",
                    title="Telemetry Exporter Failures",
                    message=f"Telemetry exporter failed {exporter_failures} times (KEEP execution unaffected).",
                    suggested_action="Check OTLP/Tempo collector health and queue backpressure.",
                )
            )
        return fired

    def list_alerts(self, tenant_id: str) -> list[AlertRecord]:
        with self._lock:
            items = [a.model_copy(deep=True) for (tid, _), a in self._alerts.items() if tid == tenant_id]
        items.sort(key=lambda a: a.updated_at, reverse=True)
        return items
