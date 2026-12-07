"""KEEP Phase 4.15 — Security Audit & Alert Payload Redaction."""

from __future__ import annotations

import re
from typing import Any

_BEARER_RE = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
_SK_RE = re.compile(r"(sk-[A-Za-z0-9]{10,})")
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
        "raw_document_content",
        "confidential_content",
    }
)


def redact_security_details(value: Any) -> Any:
    """Recursively redacts credentials, tokens, and confidential content from audit records."""
    if isinstance(value, str):
        masked = _BEARER_RE.sub("Bearer ***REDACTED***", value)
        return _SK_RE.sub("***REDACTED***", masked)
    if isinstance(value, dict):
        return {
            k: ("***REDACTED***" if str(k).strip().lower() in _SENSITIVE_KEYS else redact_security_details(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact_security_details(item) for item in value]
    return value
