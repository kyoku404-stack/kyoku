"""KEEP Phase 4.12 — Workflow & LangGraph Approval Gate."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from backend.app.agents.approvals.action_digest import verify_action_digest
from backend.app.agents.approvals.contracts import (
    ApprovalRequestCreate,
    ApprovalRequestRecord,
    ApprovalSecurityContext,
    utc_now,
)
from backend.app.agents.approvals.service import ApprovalService
from backend.app.agents.errors import ApprovalNotFoundError


async def approval_gate(
    state: dict[str, Any],
    approval_service: ApprovalService,
    context: ApprovalSecurityContext,
) -> dict[str, Any]:
    """LangGraph-compatible approval gate node backed by KEEP's persistent ApprovalService.

    LangGraph checkpoints alone are never authoritative; this gate always reads
    and validates the durable approval record in KEEP's repository.
    """
    approval_id = state.get("approval_id")
    workflow_execution_id = state.get("workflow_execution_id") or state.get("execution_id")

    request: ApprovalRequestRecord | None = None
    if approval_id:
        try:
            request = await approval_service.get_request(str(approval_id), context)
        except ApprovalNotFoundError:
            request = None
    elif workflow_execution_id:
        request = await approval_service.get_for_workflow(str(workflow_execution_id), context)

    if request is None:
        action_type = str(state.get("action_type") or "knowledge.update_summary")
        action_arguments = dict(state.get("action_arguments") or {})
        risk_level = str(state.get("risk_level") or "high")
        if not approval_service.policy_engine.requires_approval(
            context.tenant_id, action_type, risk_level, context
        ):
            return {
                **state,
                "approval_required": False,
                "action_authorized": True,
            }

        ttl_seconds = int(state.get("approval_ttl_seconds") or 1800)
        created_req, _ = await approval_service.create_request(
            ApprovalRequestCreate(
                workflow_execution_id=str(workflow_execution_id) if workflow_execution_id else None,
                tool_call_id=state.get("tool_call_id"),
                action_type=action_type,
                action_summary=str(state.get("action_summary") or f"Execute {action_type}"),
                action_arguments=action_arguments,
                evidence_refs=list(state.get("evidence_refs") or []),
                reason=str(state.get("reason") or "Approval required for protected workflow action."),
                risk_level=risk_level,  # type: ignore[arg-type]
                expires_at=utc_now() + timedelta(seconds=ttl_seconds),
                idempotency_key=str(
                    state.get("idempotency_key")
                    or f"wf_apr:{context.tenant_id}:{workflow_execution_id}:{action_type}"
                ),
                target_resource_ref=state.get("target_resource_ref"),
                action_version=state.get("action_version"),
            ),
            context,
        )
        return {
            **state,
            "approval_required": True,
            "approval_id": created_req.approval_id,
            "action_authorized": False,
        }

    if request.status == "pending":
        if request.expires_at <= utc_now():
            return {
                **state,
                "approval_required": False,
                "approval_id": request.approval_id,
                "action_authorized": False,
                "stop_reason": "expired",
            }
        return {
            **state,
            "approval_required": True,
            "approval_id": request.approval_id,
            "action_authorized": False,
        }

    if request.status == "rejected":
        return {
            **state,
            "approval_required": False,
            "approval_id": request.approval_id,
            "action_authorized": False,
            "stop_reason": "human_rejected",
        }

    if request.status != "approved":
        return {
            **state,
            "approval_required": False,
            "approval_id": request.approval_id,
            "action_authorized": False,
            "stop_reason": request.status,
        }

    # Verify digest if state carries action_arguments
    if "action_arguments" in state:
        action_type = str(state.get("action_type") or request.action_type)
        if not verify_action_digest(
            request.action_digest,
            action_type=action_type,
            action_arguments=dict(state.get("action_arguments") or {}),
            target_resource_ref=state.get("target_resource_ref", request.target_resource_ref),
            action_version=state.get("action_version", request.action_version),
        ):
            return {
                **state,
                "approval_required": False,
                "approval_id": request.approval_id,
                "action_authorized": False,
                "stop_reason": "digest_mismatch",
            }

    return {
        **state,
        "approval_required": False,
        "approval_id": request.approval_id,
        "action_authorized": True,
    }


class WorkflowApprovalCoordinator:
    """Coordinates durable workflow pause, decision checking, and safe resume."""

    def __init__(self, approval_service: ApprovalService) -> None:
        self.approval_service = approval_service

    async def evaluate_or_pause(
        self,
        *,
        state: dict[str, Any],
        context: ApprovalSecurityContext,
    ) -> dict[str, Any]:
        """Evaluates approval status for a workflow step and returns updated state."""
        return await approval_gate(state, self.approval_service, context)
