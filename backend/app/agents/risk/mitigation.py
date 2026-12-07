"""Risk mitigation helpers and overdue-review detection."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from backend.app.agents.risk.contracts import RiskMitigation, RiskRecord


def build_mitigation_plan(
    *,
    tenant_id: str,
    risk_id: str,
    action_plan: str,
    owner_id: str | None = None,
    due_date: str | None = None,
) -> RiskMitigation:
    """Construct a new RiskMitigation record."""
    return RiskMitigation(
        mitigation_id=f"mit_{uuid.uuid4().hex[:12]}",
        tenant_id=tenant_id,
        risk_id=risk_id,
        action_plan=action_plan,
        owner_id=owner_id,
        due_date=due_date,
        status="planned",
        created_at=datetime.now(UTC).isoformat(),
    )


def is_risk_review_overdue(risk: RiskRecord, *, as_of: datetime | None = None) -> bool:
    """Return True if an unresolved risk has a review_due_at in the past."""
    if risk.status == "resolved" or not risk.review_due_at:
        return False
    now = as_of or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    due = datetime.fromisoformat(risk.review_due_at)
    if due.tzinfo is None:
        due = due.replace(tzinfo=UTC)
    return due < now
