"""KEEP Phase 4.13 — Redacted Evaluation Trace Collector."""

from __future__ import annotations

import re
from typing import Any

from backend.app.agents.evaluation.contracts import (
    EvaluationTraceRecord,
    new_eval_trace_id,
    utc_now,
)

_BEARER_RE = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
_SECRET_KEY_RE = re.compile(r"(sk-[A-Za-z0-9]{10,})")
_SENSITIVE_KEYS = frozenset({"password", "secret", "token", "api_key", "authorization", "credential"})


def redact_trace_value(value: Any) -> Any:
    """Recursively redacts credentials, bearer tokens, and secret keys from evaluation traces."""
    if isinstance(value, str):
        masked = _BEARER_RE.sub("Bearer ***REDACTED***", value)
        return _SECRET_KEY_RE.sub("***REDACTED***", masked)
    if isinstance(value, dict):
        return {
            k: ("***REDACTED***" if str(k).lower() in _SENSITIVE_KEYS else redact_trace_value(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact_trace_value(item) for item in value]
    return value


class TraceCollector:
    """Captures sanitized per-case execution traces."""

    def build_trace(
        self,
        *,
        run_id: str,
        case_id: str,
        tenant_id: str,
        steps: list[dict[str, Any]],
        tool_calls: list[dict[str, Any]],
        retrieval_refs: list[str],
        token_usage: int,
        duration_ms: int,
    ) -> EvaluationTraceRecord:
        return EvaluationTraceRecord(
            trace_id=new_eval_trace_id(),
            run_id=run_id,
            case_id=case_id,
            tenant_id=tenant_id,
            steps=redact_trace_value(steps),
            tool_calls=redact_trace_value(tool_calls),
            retrieval_refs=list(retrieval_refs),
            token_usage=token_usage,
            duration_ms=duration_ms,
            created_at=utc_now(),
        )
