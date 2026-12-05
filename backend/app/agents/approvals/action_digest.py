"""KEEP Phase 4.12 — Canonical Action Digest & Payload Redaction.

Computes a deterministic SHA-256 cryptographic digest binding an approval
request to the exact action type, validated arguments, target resource, and
action version so post-approval parameter mutations are rejected.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

_DEFAULT_SENSITIVE_KEYS = frozenset(
    {
        "password",
        "secret",
        "token",
        "api_key",
        "apikey",
        "authorization",
        "private_key",
        "credential",
        "ssn",
    }
)


def canonicalize_action(
    *,
    action_type: str,
    action_arguments: dict[str, Any],
    target_resource_ref: str | None = None,
    action_version: str | None = None,
) -> str:
    """Returns a deterministic canonical JSON representation of the action."""
    payload = {
        "action_type": action_type,
        "action_arguments": action_arguments,
        "target_resource_ref": target_resource_ref,
        "action_version": action_version,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)


def compute_action_digest(
    *,
    action_type: str,
    action_arguments: dict[str, Any],
    target_resource_ref: str | None = None,
    action_version: str | None = None,
) -> str:
    """Computes the SHA-256 hex digest of the canonicalized action."""
    canonical = canonicalize_action(
        action_type=action_type,
        action_arguments=action_arguments,
        target_resource_ref=target_resource_ref,
        action_version=action_version,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_action_digest(
    expected_digest: str,
    *,
    action_type: str,
    action_arguments: dict[str, Any],
    target_resource_ref: str | None = None,
    action_version: str | None = None,
) -> bool:
    """Returns True iff the recomputed digest matches `expected_digest`."""
    actual = compute_action_digest(
        action_type=action_type,
        action_arguments=action_arguments,
        target_resource_ref=target_resource_ref,
        action_version=action_version,
    )
    return actual == expected_digest


def redact_sensitive_payload(
    payload: dict[str, Any],
    sensitive_fields: list[str] | None = None,
) -> dict[str, Any]:
    """Returns a copy of `payload` with sensitive keys masked for storage/audit."""
    extra_keys = {k.strip().lower() for k in (sensitive_fields or []) if k and k.strip()}
    blocked = _DEFAULT_SENSITIVE_KEYS | extra_keys

    def _mask(value: Any) -> Any:
        if isinstance(value, dict):
            out: dict[str, Any] = {}
            for k, v in value.items():
                if str(k).strip().lower() in blocked:
                    out[k] = "***REDACTED***"
                else:
                    out[k] = _mask(v)
            return out
        if isinstance(value, list):
            return [_mask(item) for item in value]
        return value

    masked = _mask(payload)
    return masked if isinstance(masked, dict) else {}
