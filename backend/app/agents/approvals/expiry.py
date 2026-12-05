"""KEEP Phase 4.12 — Approval Expiry Validation & Sweep Helpers."""

from __future__ import annotations

from datetime import datetime

from backend.app.agents.approvals.contracts import ApprovalRequestRecord, utc_now
from backend.app.agents.approvals.repository import BaseApprovalRepository


def is_expired(request: ApprovalRequestRecord, now: datetime | None = None) -> bool:
    """Returns True if `request.expires_at` is at or before `now`."""
    ref_now = now or utc_now()
    return request.expires_at <= ref_now


async def sweep_expired_approvals(
    repository: BaseApprovalRepository,
    tenant_id: str,
    *,
    now: datetime | None = None,
) -> list[ApprovalRequestRecord]:
    """Transitions any stale pending/approved requests to `expired`."""
    return await repository.expire_stale_requests(tenant_id, now=now or utc_now())
