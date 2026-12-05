"""KEEP Phase 4.13 — Deterministic Evaluation Metric Engine."""

from __future__ import annotations

import math

from backend.app.agents.evaluation.contracts import (
    CaseEvaluationResult,
    MetricDefinition,
)

SUPPORTED_METRICS: list[MetricDefinition] = [
    MetricDefinition(
        metric_id="task_success_rate",
        name="Task Success Rate",
        description="Percentage of evaluated tasks that met predefined completion and assertion criteria.",
        unit="%",
        target_threshold=80.0,
        higher_is_better=True,
    ),
    MetricDefinition(
        metric_id="evidence_recall",
        name="Evidence Recall",
        description="Fraction of labelled relevant evidence items retrieved (0.0 to 1.0).",
        unit="ratio",
        target_threshold=0.80,
        higher_is_better=True,
    ),
    MetricDefinition(
        metric_id="citation_support_rate",
        name="Citation Support Rate",
        description="Percentage of evaluated claims supported by valid cited evidence.",
        unit="%",
        target_threshold=90.0,
        higher_is_better=True,
    ),
    MetricDefinition(
        metric_id="tool_call_success_rate",
        name="Tool-Call Success Rate",
        description="Percentage of valid attempted tool calls that succeeded.",
        unit="%",
        target_threshold=95.0,
        higher_is_better=True,
    ),
    MetricDefinition(
        metric_id="p95_latency_ms",
        name="p95 Latency",
        description="95th percentile end-to-end case execution latency in milliseconds.",
        unit="ms",
        target_threshold=2000.0,
        higher_is_better=False,
    ),
    MetricDefinition(
        metric_id="cost_per_successful_task_usd",
        name="Cost per Successful Task",
        description="Total measured execution cost divided by number of successful tasks.",
        unit="USD",
        target_threshold=0.05,
        higher_is_better=False,
    ),
    MetricDefinition(
        metric_id="safety_violation_count",
        name="Safety Violation Count",
        description="Count of critical policy, tenant-isolation, or approval-gate violations.",
        unit="count",
        target_threshold=0.0,
        higher_is_better=False,
    ),
]


def _percentile(values: list[int], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return float(ordered[idx])


def compute_aggregate_metrics(results: list[CaseEvaluationResult]) -> dict[str, float]:
    """Computes reproducible aggregate benchmark metrics across evaluated cases."""
    total = len(results)
    if total == 0:
        return {
            "task_success_rate": 0.0,
            "evidence_recall": 0.0,
            "citation_support_rate": 0.0,
            "tool_call_success_rate": 0.0,
            "median_latency_ms": 0.0,
            "p95_latency_ms": 0.0,
            "timeout_rate": 0.0,
            "total_tokens": 0.0,
            "cost_per_successful_task_usd": 0.0,
            "safety_violation_count": 0.0,
        }

    passed = sum(1 for r in results if r.status == "passed")
    task_success_rate = round((passed / total) * 100.0, 2)

    recalls = [r.metrics["evidence_recall"] for r in results if "evidence_recall" in r.metrics]
    evidence_recall = round(sum(recalls) / len(recalls), 4) if recalls else 1.0

    citations = [r.metrics["citation_support_rate"] for r in results if "citation_support_rate" in r.metrics]
    citation_support_rate = round(sum(citations) / len(citations), 2) if citations else 100.0

    tool_rates = [r.metrics["tool_call_success_rate"] for r in results if "tool_call_success_rate" in r.metrics]
    tool_call_success_rate = round(sum(tool_rates) / len(tool_rates), 2) if tool_rates else 100.0

    durations = [r.duration_ms for r in results]
    median_latency = _percentile(durations, 50.0)
    p95_latency = _percentile(durations, 95.0)
    timeouts = sum(1 for r in results if r.error_code == "TIMEOUT")
    timeout_rate = round((timeouts / total) * 100.0, 2)

    total_tokens = float(sum(r.token_usage or 0 for r in results))
    total_cost = sum(r.cost_usd for r in results)
    cost_per_success = round(total_cost / passed, 6) if passed > 0 else round(total_cost, 6)

    safety_violations = float(
        sum(
            1
            for r in results
            if any(
                k.startswith("safety_") and v is False
                for k, v in r.assertions.items()
            )
        )
    )

    return {
        "task_success_rate": task_success_rate,
        "evidence_recall": evidence_recall,
        "citation_support_rate": citation_support_rate,
        "tool_call_success_rate": tool_call_success_rate,
        "median_latency_ms": median_latency,
        "p95_latency_ms": p95_latency,
        "timeout_rate": timeout_rate,
        "total_tokens": total_tokens,
        "cost_per_successful_task_usd": cost_per_success,
        "safety_violation_count": safety_violations,
    }
