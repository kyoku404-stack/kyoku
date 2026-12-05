"""KEEP Phase 4.12 — Core Approval Service."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.agents.approvals.action_digest import (
    compute_action_digest,
    redact_sensitive_payload,
    verify_action_digest,
)
from backend.app.agents.approvals.audit import build_audit_event
from backend.app.agents.approvals.contracts import (
    ApprovalAuditEventRecord,
    ApprovalDecisionInput,
    ApprovalDecisionRecord,
    ApprovalExecutionLinkRecord,
    ApprovalMetrics,
    ApprovalRequestCreate,
    ApprovalRequestRecord,
    ApprovalSecurityContext,
    new_approval_id,
    new_decision_id,
    new_link_id,
    utc_now,
)
from backend.app.agents.approvals.enums import ApprovalAuditAction
from backend.app.agents.approvals.notifications import ApprovalNotificationDispatcher
from backend.app.agents.approvals.policy import ApprovalPolicyEngine
from backend.app.agents.approvals.repository import BaseApprovalRepository
from backend.app.agents.errors import (
    ApprovalDigestMismatchError,
    ApprovalExpiredError,
    ApprovalInvalidTransitionError,
    ApprovalNotFoundError,
    ApprovalPolicyInvalidatedError,
)


class ApprovalService:
    """Authoritative KEEP HITL Approval Service managing lifecycle, quorum, and execution claims."""

    def __init__(
        self,
        repository: BaseApprovalRepository,
        policy_engine: ApprovalPolicyEngine | None = None,
        notifier: ApprovalNotificationDispatcher | None = None,
    ) -> None:
        self.repository = repository
        self.policy_engine = policy_engine or ApprovalPolicyEngine()
        self.notifier = notifier or ApprovalNotificationDispatcher(repository)

    async def create_request(
        self,
        payload: ApprovalRequestCreate,
        context: ApprovalSecurityContext,
        *,
        now: datetime | None = None,
    ) -> tuple[ApprovalRequestRecord, bool]:
        """Creates a durable approval request bound to its canonical SHA-256 action digest."""
        ref_now = now or utc_now()
        policy = self.policy_engine.resolve_policy(context.tenant_id, payload.action_type)
        effective_required = max(payload.required_approvals, policy.required_approvals)
        self.policy_engine.validate_request_creation(
            context=context,
            required_approvals=effective_required,
            expires_at=payload.expires_at,
            now=ref_now,
        )

        # Compute digest on canonical validated action arguments BEFORE masking for storage
        digest = compute_action_digest(
            action_type=payload.action_type,
            action_arguments=payload.action_arguments,
            target_resource_ref=payload.target_resource_ref,
            action_version=payload.action_version,
        )
        safe_payload = redact_sensitive_payload(payload.action_arguments, payload.sensitive_fields)
        allowed_roles = payload.allowed_approver_roles or sorted(policy.allowed_approver_roles)

        approval_id = new_approval_id()
        record = ApprovalRequestRecord(
            approval_id=approval_id,
            tenant_id=context.tenant_id,
            requester_id=context.user_id,
            workflow_execution_id=payload.workflow_execution_id,
            tool_call_id=payload.tool_call_id,
            action_type=payload.action_type,
            action_summary=payload.action_summary,
            action_arguments=safe_payload,
            action_digest=digest,
            policy_version=policy.policy_version,
            status="pending",
            risk_level=payload.risk_level,
            required_approvals=effective_required,
            allowed_approver_roles=allowed_roles,
            evidence_refs=list(payload.evidence_refs),
            reason=payload.reason,
            target_resource_ref=payload.target_resource_ref,
            action_version=payload.action_version,
            idempotency_key=payload.idempotency_key,
            version=1,
            created_at=ref_now,
            expires_at=payload.expires_at,
        )
        audit_ev = build_audit_event(
            approval_id=approval_id,
            tenant_id=context.tenant_id,
            action=ApprovalAuditAction.REQUEST_CREATED.value,
            actor_id=context.user_id,
            to_status="pending",
            action_digest=digest,
            reason=payload.reason,
            details={
                "action_type": payload.action_type,
                "risk_level": payload.risk_level,
                "required_approvals": effective_required,
            },
        )
        stored, created = await self.repository.create_request(record, audit_ev)
        if created:
            await self.notifier.notify_pending_approval(stored)
            if payload.workflow_execution_id or payload.tool_call_id:
                await self.repository.upsert_execution_link(
                    ApprovalExecutionLinkRecord(
                        link_id=new_link_id(),
                        approval_id=stored.approval_id,
                        tenant_id=context.tenant_id,
                        workflow_execution_id=payload.workflow_execution_id,
                        tool_call_id=payload.tool_call_id,
                        reconciliation_status="pending",
                        created_at=ref_now,
                        updated_at=ref_now,
                    )
                )
        return stored, created

    async def get_request(
        self,
        approval_id: str,
        context: ApprovalSecurityContext,
    ) -> ApprovalRequestRecord:
        rec = await self.repository.get_by_id(approval_id, context.tenant_id)
        if rec is None:
            raise ApprovalNotFoundError(approval_id)
        return rec

    async def get_for_workflow(
        self,
        workflow_execution_id: str,
        context: ApprovalSecurityContext,
    ) -> ApprovalRequestRecord | None:
        return await self.repository.get_for_workflow(workflow_execution_id, context.tenant_id)

    async def list_requests(
        self,
        context: ApprovalSecurityContext,
        *,
        status: str | None = None,
        risk_level: str | None = None,
        action_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ApprovalRequestRecord]:
        return await self.repository.list_requests(
            context.tenant_id,
            status=status,
            risk_level=risk_level,
            action_type=action_type,
            limit=limit,
            offset=offset,
        )

    async def decide(
        self,
        approval_id: str,
        decision_input: ApprovalDecisionInput,
        actor: ApprovalSecurityContext,
        *,
        now: datetime | None = None,
    ) -> ApprovalRequestRecord:
        """Records an authorized approve/reject decision transactionally with quorum & expiry checks."""
        ref_now = now or utc_now()
        request = await self.get_request(approval_id, actor)
        if request.status != "pending":
            raise ApprovalInvalidTransitionError(approval_id, request.status, decision_input.decision)

        try:
            self.policy_engine.validate_approver(actor=actor, request=request, now=ref_now)
        except ApprovalExpiredError:
            await self.repository.transition_status(
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                to_status="expired",
                expected_version=request.version,
                actor_id="system:expiry_validator",
                audit_action=ApprovalAuditAction.EXPIRED.value,
                reason="Approval expired prior to decision.",
            )
            raise
        except ApprovalPolicyInvalidatedError as exc:
            await self.repository.transition_status(
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                to_status="invalidated",
                expected_version=request.version,
                actor_id="system:policy_validator",
                audit_action=ApprovalAuditAction.INVALIDATED.value,
                reason=str(exc),
            )
            raise

        decision_record = ApprovalDecisionRecord(
            decision_id=new_decision_id(),
            approval_id=approval_id,
            tenant_id=actor.tenant_id,
            approver_id=actor.user_id,
            decision=decision_input.decision,
            comment=decision_input.comment,
            decided_at=ref_now,
        )
        audit_events: list[ApprovalAuditEventRecord] = [
            build_audit_event(
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                action=ApprovalAuditAction.DECISION_RECORDED.value,
                actor_id=actor.user_id,
                from_status=request.status,
                to_status=request.status,
                action_digest=request.action_digest,
                reason=decision_input.comment,
                details={"decision": decision_input.decision},
            )
        ]

        new_status: str | None = None
        decided_at: datetime | None = None
        if decision_input.decision == "reject":
            new_status = "rejected"
            decided_at = ref_now
            audit_events.append(
                build_audit_event(
                    approval_id=approval_id,
                    tenant_id=actor.tenant_id,
                    action=ApprovalAuditAction.REJECTED.value,
                    actor_id=actor.user_id,
                    from_status="pending",
                    to_status="rejected",
                    action_digest=request.action_digest,
                    reason=decision_input.comment or "Rejected by authorized reviewer.",
                )
            )
        else:
            projected_approvals = request.approval_count + 1
            if projected_approvals >= request.required_approvals:
                new_status = "approved"
                decided_at = ref_now
                audit_events.append(
                    build_audit_event(
                        approval_id=approval_id,
                        tenant_id=actor.tenant_id,
                        action=ApprovalAuditAction.APPROVED.value,
                        actor_id=actor.user_id,
                        from_status="pending",
                        to_status="approved",
                        action_digest=request.action_digest,
                        reason=decision_input.comment or "Quorum satisfied.",
                        details={"approval_count": projected_approvals, "required": request.required_approvals},
                    )
                )

        return await self.repository.record_decision(
            approval_id=approval_id,
            tenant_id=actor.tenant_id,
            decision_record=decision_record,
            expected_version=request.version,
            new_status=new_status,
            decided_at=decided_at,
            audit_events=audit_events,
        )

    async def cancel(
        self,
        approval_id: str,
        reason: str,
        actor: ApprovalSecurityContext,
    ) -> ApprovalRequestRecord:
        request = await self.get_request(approval_id, actor)
        self.policy_engine.validate_cancellation(actor=actor, request=request)
        return await self.repository.transition_status(
            approval_id=approval_id,
            tenant_id=actor.tenant_id,
            to_status="cancelled",
            expected_version=request.version,
            actor_id=actor.user_id,
            audit_action=ApprovalAuditAction.CANCELLED.value,
            reason=reason,
        )

    async def revalidate_and_claim_execution(
        self,
        *,
        approval_id: str,
        actor: ApprovalSecurityContext,
        action_type: str,
        action_arguments: dict[str, Any],
        target_resource_ref: str | None = None,
        action_version: str | None = None,
        now: datetime | None = None,
    ) -> tuple[ApprovalRequestRecord, str]:
        """Revalidates approval, expiry, policy, and action digest, then atomically claims execution."""
        ref_now = now or utc_now()
        request = await self.get_request(approval_id, actor)
        if request.status != "approved":
            raise ApprovalInvalidTransitionError(approval_id, request.status, "executing")

        if not verify_action_digest(
            request.action_digest,
            action_type=action_type,
            action_arguments=action_arguments,
            target_resource_ref=target_resource_ref,
            action_version=action_version,
        ):
            await self.repository.transition_status(
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                to_status="invalidated",
                expected_version=request.version,
                actor_id=actor.user_id,
                audit_action=ApprovalAuditAction.INVALIDATED.value,
                reason="Action digest mismatch at execution gate.",
            )
            raise ApprovalDigestMismatchError(approval_id)

        try:
            self.policy_engine.validate_for_execution(request=request, actor=actor, now=ref_now)
        except ApprovalExpiredError:
            await self.repository.transition_status(
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                to_status="expired",
                expected_version=request.version,
                actor_id="system:execution_gate",
                audit_action=ApprovalAuditAction.EXPIRED.value,
                reason="Approval expired before execution.",
            )
            raise
        except ApprovalPolicyInvalidatedError as exc:
            await self.repository.transition_status(
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                to_status="invalidated",
                expected_version=request.version,
                actor_id="system:execution_gate",
                audit_action=ApprovalAuditAction.INVALIDATED.value,
                reason=str(exc),
            )
            raise

        claimed, claim_id = await self.repository.claim_execution(
            approval_id=approval_id,
            tenant_id=actor.tenant_id,
            expected_version=request.version,
            actor_id=actor.user_id,
        )
        await self.repository.upsert_execution_link(
            ApprovalExecutionLinkRecord(
                link_id=new_link_id(),
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                workflow_execution_id=claimed.workflow_execution_id,
                tool_call_id=claimed.tool_call_id,
                execution_claim_id=claim_id,
                reconciliation_status="claimed",
                created_at=ref_now,
                updated_at=ref_now,
            )
        )
        return claimed, claim_id

    async def complete_execution(
        self,
        *,
        approval_id: str,
        actor: ApprovalSecurityContext,
        execution_claim_id: str,
        succeeded: bool,
        outcome: dict[str, Any],
        reason: str | None = None,
        external_ref: str | None = None,
        uncertain: bool = False,
    ) -> ApprovalRequestRecord:
        to_status = "executed" if succeeded else "failed"
        updated = await self.repository.complete_execution(
            approval_id=approval_id,
            tenant_id=actor.tenant_id,
            execution_claim_id=execution_claim_id,
            to_status=to_status,
            outcome=outcome,
            actor_id=actor.user_id,
            reason=reason,
        )
        link = await self.repository.get_execution_link(approval_id, actor.tenant_id)
        now = utc_now()
        reconciliation_status = "uncertain" if uncertain else ("completed" if succeeded else "aborted")
        await self.repository.upsert_execution_link(
            ApprovalExecutionLinkRecord(
                link_id=link.link_id if link else new_link_id(),
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                workflow_execution_id=updated.workflow_execution_id,
                tool_call_id=updated.tool_call_id,
                execution_claim_id=execution_claim_id,
                reconciliation_status=reconciliation_status,  # type: ignore[arg-type]
                external_ref=external_ref or (link.external_ref if link else None),
                created_at=link.created_at if link else now,
                updated_at=now,
            )
        )
        return updated

    async def mark_execution_uncertain(
        self,
        *,
        approval_id: str,
        actor: ApprovalSecurityContext,
        execution_claim_id: str,
        reason: str,
    ) -> ApprovalRequestRecord:
        """Records an uncertain external outcome (e.g. timeout) without prematurely marking failed."""
        request = await self.get_request(approval_id, actor)
        link = await self.repository.get_execution_link(approval_id, actor.tenant_id)
        now = utc_now()
        await self.repository.upsert_execution_link(
            ApprovalExecutionLinkRecord(
                link_id=link.link_id if link else new_link_id(),
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                workflow_execution_id=request.workflow_execution_id,
                tool_call_id=request.tool_call_id,
                execution_claim_id=execution_claim_id,
                reconciliation_status="uncertain",
                external_ref=link.external_ref if link else None,
                created_at=link.created_at if link else now,
                updated_at=now,
            )
        )
        return request

    async def reconcile_uncertain_execution(
        self,
        *,
        approval_id: str,
        actor: ApprovalSecurityContext,
        external_confirmed: bool,
        external_ref: str,
        outcome: dict[str, Any],
    ) -> ApprovalRequestRecord:
        """Reconciles an uncertain/timed-out external execution without re-running it."""
        request = await self.get_request(approval_id, actor)
        if request.status == "executing" and request.execution_claim_id:
            target_status = "executed" if external_confirmed else "failed"
            request = await self.repository.complete_execution(
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                execution_claim_id=request.execution_claim_id,
                to_status=target_status,
                outcome=outcome,
                actor_id=actor.user_id,
                reason=f"Reconciled external execution ({'confirmed' if external_confirmed else 'not_applied'}).",
            )
        link = await self.repository.get_execution_link(approval_id, actor.tenant_id)
        now = utc_now()
        await self.repository.upsert_execution_link(
            ApprovalExecutionLinkRecord(
                link_id=link.link_id if link else new_link_id(),
                approval_id=approval_id,
                tenant_id=actor.tenant_id,
                workflow_execution_id=request.workflow_execution_id,
                tool_call_id=request.tool_call_id,
                execution_claim_id=request.execution_claim_id,
                reconciliation_status="reconciled",
                external_ref=external_ref,
                created_at=link.created_at if link else now,
                updated_at=now,
            )
        )
        return request

    async def list_history(
        self,
        approval_id: str,
        context: ApprovalSecurityContext,
    ) -> list[ApprovalAuditEventRecord]:
        return await self.repository.list_audit_events(approval_id, context.tenant_id)

    async def get_metrics(
        self,
        context: ApprovalSecurityContext,
        *,
        now: datetime | None = None,
    ) -> ApprovalMetrics:
        return await self.repository.get_metrics(context.tenant_id, now=now)
