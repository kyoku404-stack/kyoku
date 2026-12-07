# Phase 4.14 — Agent Monitoring & Observability Architecture

**Branch:** `agent/ai-lead/feature/phase-4.14-agent-monitoring-observability`  
**Status:** Active Implementation  
**Specification:** [`devdocs/p4/p4.14.txt`](../../devdocs/p4/p4.14.txt)

---

## 1. Architectural Principle

Phase 4.14 provides end-to-end operational visibility across KEEP's AI agents, LangGraph workflows, tool calls, HITL approvals, and evaluation pipelines—linking authoritative KEEP business records to correlated traces, structured JSON logs, bounded-label metrics, and calibrated alerts.

- **KEEP DB Remains Authoritative:** Telemetry backends help diagnose behavior, while KEEP's database remains the authoritative source of truth for execution status, workflow history, and approval decisions.
- **Non-Blocking Telemetry Outage Resilience:** Bounded queues, strict timeouts, and drop-oldest backpressure guarantee that a telemetry exporter outage never crashes or blocks a KEEP workflow.
- **Bounded Metric Labels & Redaction:** High-cardinality identifiers (`trace_id`, `user_id`, `execution_id`, raw prompts) are forbidden as metric labels; all traces and logs redact credentials, bearer tokens, and confidential payloads before export.

---

## 2. Module Layout

```
backend/app/agents/observability/
├── __init__.py          # Public exports (preserving 4.2/4.3 telemetry & workflow_tracing)
├── config.py            # ObservabilityConfig (exporter timeouts, bounded queue, retention)
├── attributes.py        # Canonical keep.* span attributes & bounded-label validator
├── context.py           # Async/worker TraceContext propagation via contextvars
├── redaction.py         # Secret, token & confidential argument redaction
├── tracing.py           # KeepTracer, parent/child SpanRecord, approval wait events, safe exporter
├── metrics.py           # AgentObservabilityMetrics (Prometheus/OTel-aligned counters & histograms)
├── logging_config.py    # Correlated structured JSON logger
├── alerts.py            # AlertRuleEngine (failure spike, p95 latency, retries, stuck, backlog, exporter)
├── health.py            # Dependency & telemetry subsystem health checks
├── diagnostics.py       # ExecutionDiagnosticsService linking DB records, traces, logs & alerts
└── repository.py        # BaseObservabilityRepository, InMemory & SqlAlchemy (`execution_diagnostics`)
```

Infrastructure & dashboard configs live outside `backend/` under `observability/` (`docker-compose.yml`, `prometheus/prometheus.yml`, `grafana/dashboards/`, `tempo/config.yml`, `loki/config.yml`).
