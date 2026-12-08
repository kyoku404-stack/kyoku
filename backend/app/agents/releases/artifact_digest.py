"""Canonical content digest helpers for immutable release artifacts."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def compute_canonical_digest(payload: Any) -> str:
    """Compute a deterministic SHA-256 hex digest over canonicalized JSON."""
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def compute_manifest_digests(
    *,
    agent_id: str,
    version: str,
    prompt_text: str,
    config: dict[str, Any],
    tool_versions: tuple[str, ...] | list[str],
    workflow_version: str | None,
) -> tuple[str, str, str]:
    """Return (artifact_digest, prompt_digest, config_digest)."""
    prompt_digest = compute_canonical_digest({"prompt": prompt_text})
    config_digest = compute_canonical_digest(config)
    artifact_digest = compute_canonical_digest(
        {
            "agent_id": agent_id,
            "version": version,
            "prompt_digest": prompt_digest,
            "config_digest": config_digest,
            "tool_versions": sorted(tool_versions),
            "workflow_version": workflow_version,
        }
    )
    return artifact_digest, prompt_digest, config_digest
