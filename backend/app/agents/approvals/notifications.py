"""KEEP Phase 4.12 — Approval Notification Dispatcher."""

from __future__ import annotations

from backend.app.agents.approvals.contracts import (
    ApprovalNotificationRecord,
    ApprovalRequestRecord,
    new_notification_id,
    utc_now,
)
from backend.app.agents.approvals.repository import BaseApprovalRepository


class ApprovalNotificationDispatcher:
    """Queues and persists durable approval notifications for eligible approver roles."""

    def __init__(self, repository: BaseApprovalRepository) -> None:
        self.repository = repository

    async def notify_pending_approval(
        self,
        request: ApprovalRequestRecord,
        *,
        channel: str = "in_app",
    ) -> list[ApprovalNotificationRecord]:
        now = utc_now()
        roles = request.allowed_approver_roles or ["org_admin"]
        records = [
            ApprovalNotificationRecord(
                notification_id=new_notification_id(),
                approval_id=request.approval_id,
                tenant_id=request.tenant_id,
                recipient_role=role,
                channel=channel,
                status="sent",
                delivered_at=now,
                created_at=now,
            )
            for role in roles
        ]
        return await self.repository.create_notifications(records)
