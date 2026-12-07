"""Deterministic signal deduplication fingerprinting for Phase 4.17."""

from __future__ import annotations

import hashlib


def compute_dedup_fingerprint(
    *,
    tenant_id: str,
    source: str,
    signal_type: str,
    resource_type: str,
    resource_id: str,
) -> str:
    """Compute a tenant-scoped fingerprint so repeated identical signals deduplicate
    without merging unrelated resources or signal categories."""
    raw = "|".join(
        [
            tenant_id.strip(),
            source.strip().lower(),
            signal_type.strip().lower(),
            resource_type.strip().lower(),
            resource_id.strip(),
        ]
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
