"""Periodic governance review scheduling and overdue-review detection."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from backend.app.agents.governance.contracts import GovernanceReview


def compute_next_review_due(
    *,
    from_time: datetime | None = None,
    interval_days: int = 90,
) -> datetime:
    """Compute the next scheduled governance review timestamp in UTC."""
    base = from_time or datetime.now(UTC)
    if base.tzinfo is None:
        base = base.replace(tzinfo=UTC)
    return base + timedelta(days=max(1, interval_days))


def is_review_overdue(review: GovernanceReview, *, as_of: datetime | None = None) -> bool:
    """Return True when an uncompleted review is past its scheduled_for timestamp."""
    if review.status == "completed" or review.completed_at is not None:
        return False
    now = as_of or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    scheduled = datetime.fromisoformat(review.scheduled_for)
    if scheduled.tzinfo is None:
        scheduled = scheduled.replace(tzinfo=UTC)
    return scheduled < now
