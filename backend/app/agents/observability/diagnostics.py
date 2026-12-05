"""KEEP Phase 4.14 — Execution Diagnostics & Operations Service."""

from __future__ import annotations

from backend.app.agents.errors import (
    ObservabilityExecutionNotFoundError,
    ObservabilityTraceNotFoundError,
)
from backend.app.agents.observability.alerts import AlertRecord, AlertRuleEngine
from backend.app.agents.observability.health import ObservabilityHealthChecker
from backend.app.agents.observability.logging_config import (
    CorrelatedJsonLogger,
    StructuredLogEvent,
)
from backend.app.agents.observability.metrics import AgentObservabilityMetrics
from backend.app.agents.observability.repository import (
    BaseObservabilityRepository,
    ExecutionDiagnosticRecord,
)
from backend.app.agents.observability.tracing import KeepTracer, TraceRecord


class ExecutionDiagnosticsService:
    """Coordinates distributed traces, metrics, correlated logs, alerts, and durable diagnostics."""

    def __init__(
        self,
        repository: BaseObservabilityRepository,
        tracer: KeepTracer | None = None,
        metrics: AgentObservabilityMetrics | None = None,
        logger: CorrelatedJsonLogger | None = None,
        alert_engine: AlertRuleEngine | None = None,
    ) -> None:
        self.repository = repository
        self.tracer = tracer or KeepTracer()
        self.metrics = metrics or AgentObservabilityMetrics()
        self.logger = logger or CorrelatedJsonLogger()
        self.alert_engine = alert_engine or AlertRuleEngine()
        self.health_checker = ObservabilityHealthChecker(self.tracer)

    async def record_execution_summary(
        self,
        *,
        tenant_id: str,
        execution_id: str,
        workflow_id: str,
        agent_id: str,
        trace_id: str,
        outcome: str,
        duration_ms: int,
        retries: int = 0,
        token_usage: int = 0,
        error_code: str | None = None,
        workflow_execution_id: str | None = None,
        service_version: str = "4.14.0",
    ) -> ExecutionDiagnosticRecord:
        """Persists durable diagnostic link, updates bounded metrics, logs event, and evaluates alerts."""
        diag = ExecutionDiagnosticRecord(
            tenant_id=tenant_id,
            execution_id=execution_id,
            workflow_execution_id=workflow_execution_id or execution_id,
            agent_id=agent_id,
            trace_id=trace_id,
            service_version=service_version,
            duration_ms=duration_ms,
            retry_count=retries,
            token_usage=token_usage,
            outcome=outcome,
            error_code=error_code,
        )
        stored = await self.repository.upsert_diagnostic(diag)
        self.metrics.record_workflow_execution(
            tenant_id=tenant_id,
            workflow_id=workflow_id,
            outcome=outcome,
            duration_ms=float(duration_ms),
            tokens=token_usage,
        )
        self.metrics.record_agent_execution(
            tenant_id=tenant_id,
            agent_id=agent_id,
            outcome=outcome,
            duration_ms=float(duration_ms),
            retries=retries,
        )
        self.logger.log(
            f"execution_{outcome}",
            tenant_id=tenant_id,
            severity="ERROR" if outcome in ("failed", "timed_out") else "INFO",
            component="workflow",
            execution_id=execution_id,
            workflow_execution_id=workflow_execution_id or execution_id,
            trace_id=trace_id,
            error_code=error_code,
            outcome=outcome,
            details={"agent_id": agent_id, "duration_ms": duration_ms, "retries": retries},
        )
        overview = self.metrics.get_overview(tenant_id)
        self.alert_engine.evaluate(
            tenant_id=tenant_id,
            error_rate_percent=float(overview["error_rate_percent"]),  # type: ignore[arg-type]
            p95_latency_ms=float(overview["p95_latency_ms"]),  # type: ignore[arg-type]
            total_retries=int(overview["total_retries"]),  # type: ignore[arg-type]
            exporter_failures=self.tracer.exporter_failures,
            latest_trace_id=trace_id,
            latest_execution_id=execution_id,
        )
        return stored

    async def get_overview(self, tenant_id: str) -> dict[str, object]:
        overview = self.metrics.get_overview(tenant_id)
        alerts = self.alert_engine.list_alerts(tenant_id)
        recent = await self.repository.list_diagnostics(tenant_id, limit=10)
        return {
            **overview,
            "active_alerts_count": sum(1 for a in alerts if a.status == "active"),
            "recent_executions": [r.model_dump(mode="json") for r in recent],
            "health": self.health_checker.get_health(),
        }

    async def get_execution_diagnostics(
        self,
        execution_id: str,
        tenant_id: str,
    ) -> ExecutionDiagnosticRecord:
        rec = await self.repository.get_by_execution_id(execution_id, tenant_id)
        if rec is None:
            raise ObservabilityExecutionNotFoundError(execution_id)
        return rec

    async def get_execution_events(
        self,
        execution_id: str,
        tenant_id: str,
    ) -> list[StructuredLogEvent]:
        await self.get_execution_diagnostics(execution_id, tenant_id)
        return self.logger.list_for_execution(execution_id, tenant_id)

    def get_trace(self, trace_id: str, tenant_id: str) -> TraceRecord:
        trace = self.tracer.get_trace(trace_id, tenant_id)
        if trace is None:
            raise ObservabilityTraceNotFoundError(trace_id)
        return trace

    def get_agent_metrics(self, tenant_id: str, agent_id: str) -> dict[str, object]:
        return self.metrics.get_agent_metrics(tenant_id, agent_id)

    def get_dependencies(self) -> dict[str, object]:
        errors = self.metrics.get_dependency_summary()
        return {
            "dependencies": [
                {"name": name, "error_count": count, "status": "degraded" if count > 0 else "healthy"}
                for name, count in errors.items()
            ],
            "telemetry": self.health_checker.get_health(),
        }

    def list_alerts(self, tenant_id: str) -> list[AlertRecord]:
        return self.alert_engine.list_alerts(tenant_id)

    def get_health(self) -> dict[str, object]:
        return self.health_checker.get_health()
