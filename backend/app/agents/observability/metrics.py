"""KEEP Phase 4.14 — Bounded-Label Agent & Workflow Observability Metrics."""

from __future__ import annotations

import collections
import math
import threading

from backend.app.agents.observability.attributes import validate_metric_labels
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return round(float(ordered[idx]), 2)


class AgentObservabilityMetrics:
    """Prometheus-compatible agent, workflow, tool, retry, approval, and token metrics."""

    def __init__(self, registry: CollectorRegistry | None = None) -> None:
        self.registry = registry or CollectorRegistry(auto_describe=True)
        self._lock = threading.Lock()

        self.workflow_executions_total = Counter(
            "keep_workflow_executions_total",
            "Total workflow executions by bounded outcome.",
            ["workflow_id", "outcome"],
            registry=self.registry,
        )
        self.agent_executions_total = Counter(
            "keep_agent_executions_total",
            "Total agent executions by agent_id and outcome.",
            ["agent_id", "outcome"],
            registry=self.registry,
        )
        self.workflow_duration_seconds = Histogram(
            "keep_workflow_duration_seconds",
            "End-to-end workflow latency distribution in seconds.",
            ["workflow_id"],
            registry=self.registry,
        )
        self.agent_duration_seconds = Histogram(
            "keep_agent_duration_seconds",
            "Per-agent execution latency distribution in seconds.",
            ["agent_id"],
            registry=self.registry,
        )
        self.tool_calls_total = Counter(
            "keep_tool_calls_total",
            "Total tool calls grouped by tool_id and outcome.",
            ["tool_id", "outcome"],
            registry=self.registry,
        )
        self.agent_retries_total = Counter(
            "keep_agent_retries_total",
            "Total agent/tool retries.",
            ["agent_id"],
            registry=self.registry,
        )
        self.approval_pending = Gauge(
            "keep_approval_pending",
            "Current pending approval count.",
            registry=self.registry,
        )
        self.llm_tokens_total = Counter(
            "keep_llm_tokens_total",
            "Token usage by model_id and usage_type.",
            ["model_id", "usage_type"],
            registry=self.registry,
        )
        self.dependency_errors_total = Counter(
            "keep_dependency_errors_total",
            "Errors reported by external dependencies.",
            ["dependency", "error_category"],
            registry=self.registry,
        )

        # Bounded sliding-window summaries by tenant_id / agent_id for API queries
        self._tenant_durations_ms: dict[str, collections.deque[float]] = {}
        self._tenant_outcomes: dict[str, collections.Counter[str]] = {}
        self._tenant_tokens: dict[str, int] = {}
        self._tenant_retries: dict[str, int] = {}
        self._agent_durations_ms: dict[tuple[str, str], collections.deque[float]] = {}
        self._agent_outcomes: dict[tuple[str, str], collections.Counter[str]] = {}
        self._agent_retries: dict[tuple[str, str], int] = {}
        self._tool_outcomes: dict[tuple[str, str], int] = {}
        self._dependency_errors: dict[str, int] = {}

    def record_workflow_execution(
        self,
        *,
        tenant_id: str,
        workflow_id: str,
        outcome: str,
        duration_ms: float,
        tokens: int = 0,
    ) -> None:
        safe = validate_metric_labels({"workflow_id": workflow_id, "outcome": outcome})
        self.workflow_executions_total.labels(workflow_id=safe["workflow_id"], outcome=safe["outcome"]).inc()
        self.workflow_duration_seconds.labels(workflow_id=safe["workflow_id"]).observe(max(0.0, duration_ms / 1000.0))
        with self._lock:
            dq = self._tenant_durations_ms.setdefault(tenant_id, collections.deque(maxlen=1000))
            dq.append(float(duration_ms))
            cnt = self._tenant_outcomes.setdefault(tenant_id, collections.Counter())
            cnt[safe["outcome"]] += 1
            self._tenant_tokens[tenant_id] = self._tenant_tokens.get(tenant_id, 0) + max(0, tokens)

    def record_agent_execution(
        self,
        *,
        tenant_id: str,
        agent_id: str,
        outcome: str,
        duration_ms: float,
        retries: int = 0,
    ) -> None:
        safe = validate_metric_labels({"agent_id": agent_id, "outcome": outcome})
        self.agent_executions_total.labels(agent_id=safe["agent_id"], outcome=safe["outcome"]).inc()
        self.agent_duration_seconds.labels(agent_id=safe["agent_id"]).observe(max(0.0, duration_ms / 1000.0))
        if retries > 0:
            self.agent_retries_total.labels(agent_id=safe["agent_id"]).inc(retries)
        with self._lock:
            key = (tenant_id, safe["agent_id"])
            dq = self._agent_durations_ms.setdefault(key, collections.deque(maxlen=1000))
            dq.append(float(duration_ms))
            cnt = self._agent_outcomes.setdefault(key, collections.Counter())
            cnt[safe["outcome"]] += 1
            self._agent_retries[key] = self._agent_retries.get(key, 0) + max(0, retries)
            self._tenant_retries[tenant_id] = self._tenant_retries.get(tenant_id, 0) + max(0, retries)

    def record_tool_call(self, *, tool_id: str, outcome: str) -> None:
        safe = validate_metric_labels({"tool_id": tool_id, "outcome": outcome})
        self.tool_calls_total.labels(tool_id=safe["tool_id"], outcome=safe["outcome"]).inc()
        with self._lock:
            key = (safe["tool_id"], safe["outcome"])
            self._tool_outcomes[key] = self._tool_outcomes.get(key, 0) + 1

    def record_tokens(self, *, model_id: str, usage_type: str, count: int) -> None:
        safe = validate_metric_labels({"model_id": model_id, "usage_type": usage_type})
        if count > 0:
            self.llm_tokens_total.labels(model_id=safe["model_id"], usage_type=safe["usage_type"]).inc(count)

    def record_dependency_error(self, *, dependency: str, error_category: str) -> None:
        safe = validate_metric_labels({"dependency": dependency, "error_category": error_category})
        self.dependency_errors_total.labels(
            dependency=safe["dependency"], error_category=safe["error_category"]
        ).inc()
        with self._lock:
            self._dependency_errors[safe["dependency"]] = self._dependency_errors.get(safe["dependency"], 0) + 1

    def get_overview(self, tenant_id: str) -> dict[str, object]:
        with self._lock:
            durs = list(self._tenant_durations_ms.get(tenant_id, ()))
            outcomes = dict(self._tenant_outcomes.get(tenant_id, {}))
            total = sum(outcomes.values())
            failed = outcomes.get("failed", 0) + outcomes.get("timed_out", 0)
            error_rate = round((failed / total) * 100.0, 2) if total > 0 else 0.0
            return {
                "tenant_id": tenant_id,
                "total_executions": total,
                "succeeded_executions": outcomes.get("succeeded", 0),
                "failed_executions": failed,
                "error_rate_percent": error_rate,
                "p50_latency_ms": _percentile(durs, 50.0),
                "p95_latency_ms": _percentile(durs, 95.0),
                "total_retries": self._tenant_retries.get(tenant_id, 0),
                "total_tokens": self._tenant_tokens.get(tenant_id, 0),
            }

    def get_agent_metrics(self, tenant_id: str, agent_id: str) -> dict[str, object]:
        with self._lock:
            key = (tenant_id, agent_id)
            durs = list(self._agent_durations_ms.get(key, ()))
            outcomes = dict(self._agent_outcomes.get(key, {}))
            total = sum(outcomes.values())
            failed = outcomes.get("failed", 0) + outcomes.get("timed_out", 0)
            return {
                "tenant_id": tenant_id,
                "agent_id": agent_id,
                "total_executions": total,
                "outcomes": outcomes,
                "error_rate_percent": round((failed / total) * 100.0, 2) if total > 0 else 0.0,
                "p50_latency_ms": _percentile(durs, 50.0),
                "p95_latency_ms": _percentile(durs, 95.0),
                "retries": self._agent_retries.get(key, 0),
            }

    def get_dependency_summary(self) -> dict[str, int]:
        with self._lock:
            return dict(self._dependency_errors)
