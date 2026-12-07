"""KEEP Phase 4.14 — Telemetry & Log Redaction."""

from __future__ import annotations

import re
from typing import Any

_BEARER_RE = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
_SK_KEY_RE = re.compile(r"(sk-[A-Za-z0-9]{10,})")

_SENSITIVE_KEYS = frozenset(
    {
        "password",
        "secret",
        "token",
        "access_token",
        "refresh_token",
        "api_key",
        "apikey",
        "authorization",
        "private_key",
        "credential",
        "raw_prompt",
        "confidential_payload",
    }
)


def redact_telemetry_payload(value: Any) -> Any:
    """Recursively redacts secrets, bearer tokens, and confidential fields prior to telemetry export."""
    if isinstance(value, str):
        masked = _BEARER_RE.sub("Bearer ***REDACTED***", value)
        return _SK_KEY_RE.sub("***REDACTED***", masked)
    if isinstance(value, dict):
        return {
            k: ("***REDACTED***" if str(k).strip().lower() in _SENSITIVE_KEYS else redact_telemetry_payload(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact_telemetry_payload(item) for item in value]
    return value
