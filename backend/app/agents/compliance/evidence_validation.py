"""Deterministic compliance evidence validation rules for Phase 4.16."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from backend.app.agents.compliance.contracts import (
    EvidenceReference,
    EvidenceValidationResult,
)
from backend.app.agents.errors import GovernanceTenantMismatchError

AUTHORITATIVE_SOURCE_TYPES: frozenset[str] = frozenset(
    {
        "evaluation",
        "security_policy",
        "security_audit",
        "approval",
        "observability",
        "research",
    }
)


def validate_evidence_reference(
    evidence: EvidenceReference,
    *,
    expected_tenant_id: str,
    source_tenant_id: str | None = None,
    revoked: bool = False,
    max_age_days: int = 90,
    as_of: datetime | None = None,
) -> EvidenceValidationResult:
    """Verify tenant ownership, source authority, revocation status, and freshness."""
    if evidence.tenant_id != expected_tenant_id:
        raise GovernanceTenantMismatchError(
            "Evidence reference belongs to a different tenant."
        )
    if source_tenant_id is not None and source_tenant_id != expected_tenant_id:
        raise GovernanceTenantMismatchError(
            "Underlying KEEP source record belongs to a different tenant."
        )

    if evidence.source_type not in AUTHORITATIVE_SOURCE_TYPES:
        return EvidenceValidationResult(
            valid=False,
            status="rejected",
            reason=f"Source type '{evidence.source_type}' is not authoritative for compliance evidence.",
        )

    if revoked or evidence.status == "rejected":
        return EvidenceValidationResult(
            valid=False,
            status="rejected",
            reason="Underlying evidence record has been revoked or rejected.",
        )

    now = as_of or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)

    if evidence.expires_at:
        expires = datetime.fromisoformat(evidence.expires_at)
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if expires < now:
            return EvidenceValidationResult(
                valid=False,
                status="stale",
                reason="Evidence has passed its expiration timestamp.",
                stale=True,
            )

    collected = datetime.fromisoformat(evidence.collected_at)
    if collected.tzinfo is None:
        collected = collected.replace(tzinfo=UTC)
    if now - collected > timedelta(days=max_age_days):
        return EvidenceValidationResult(
            valid=False,
            status="stale",
            reason=f"Evidence is older than {max_age_days} days.",
            stale=True,
        )

    if evidence.status == "stale":
        return EvidenceValidationResult(
            valid=False,
            status="stale",
            reason="Evidence is marked stale and requires reassessment.",
            stale=True,
        )

    return EvidenceValidationResult(
        valid=True,
        status="verified",
        reason="Evidence verified against tenant, authority, and freshness rules.",
        stale=False,
    )
