"""KEEP Phase 4.14 — Canonical Telemetry Attributes & Bounded Label Guard."""

from __future__ import annotations

from typing import Any

# Canonical KEEP span attribute keys
ATTR_TENANT_ID = "keep.tenant_id"
ATTR_EXECUTION_ID = "keep.execution_id"
ATTR_WORKFLOW_EXECUTION_ID = "keep.workflow_execution_id"
ATTR_WORKFLOW_ID = "keep.workflow_id"
ATTR_AGENT_ID = "keep.agent_id"
ATTR_TOOL_ID = "keep.tool_id"
ATTR_APPROVAL_ID = "keep.approval_id"
ATTR_EVAL_RUN_ID = "keep.eval_run_id"
ATTR_OPERATION = "keep.operation"
ATTR_ERROR_CATEGORY = "keep.error_category"

# Bounded Prometheus label allowlist (high-cardinality IDs strictly excluded)
ALLOWED_BOUNDED_METRIC_LABELS = frozenset(
    {
        "workflow_id",
        "agent_id",
        "tool_id",
        "outcome",
        "model_id",
        "provider",
        "usage_type",
        "dependency",
        "error_category",
    }
)

FORBIDDEN_HIGH_CARDINALITY_LABELS = frozenset(
    {
        "trace_id",
        "span_id",
        "user_id",
        "execution_id",
        "workflow_execution_id",
        "document_id",
        "raw_prompt",
        "prompt",
        "tenant_id",
    }
)


def validate_metric_labels(labels: dict[str, Any]) -> dict[str, str]:
    """Filters/validates metric labels so unbounded identifiers never enter Prometheus series."""
    sanitized: dict[str, str] = {}
    for k, v in labels.items():
        key = str(k).strip().lower()
        if key in FORBIDDEN_HIGH_CARDINALITY_LABELS:
            raise ValueError(f"High-cardinality label '{key}' is forbidden in Prometheus metrics.")
        if key not in ALLOWED_BOUNDED_METRIC_LABELS:
            raise ValueError(f"Unbounded or unrecognized metric label '{key}'.")
        sanitized[key] = str(v)[:64]
    return sanitized
