"""KEEP Phase 4.12 — Tool Execution Gate (Phase 4.6 Integration).

Verifies durable KEEP approval, policy validity, expiry, and canonical
`action_digest` immediately before executing a protected tool call, using
atomic execution claims and reconciliation for uncertain external outcomes.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any

from backend.app.agents.approvals.contracts import (
    ApprovalRequestCreate,
    ApprovalSecurityContext,
    utc_now,
)
from backend.app.agents.approvals.service import ApprovalService
from backend.app.agents.errors import (
    ApprovalDigestMismatchError,
    ApprovalExpiredError,
    ApprovalInvalidTransitionError,
    ApprovalPolicyInvalidatedError,
)
from backend.app.agents.tools.contracts import (
    ToolCallRequest,
    ToolCallResult,
    ToolContext,
)
from backend.app.agents.tools.executor import KeepToolExecutor


def _to_approval_context(tool_ctx: ToolContext) -> ApprovalSecurityContext:
    return ApprovalSecurityContext(
        tenant_id=tool_ctx.tenant_id,
        user_id=tool_ctx.user_id,
        roles=list(tool_ctx.roles),
        permissions=list(getattr(tool_ctx, "permissions", ())),
    )


class ToolExecutionGate:
    """Enforces KEEP HITL approval and digest revalidation around Phase 4.6 ToolExecutor."""

    def __init__(
        self,
        approval_service: ApprovalService,
        tool_executor: KeepToolExecutor | None = None,
    ) -> None:
        self.approval_service = approval_service
        self.tool_executor = tool_executor

    async def execute_with_approval(
        self,
        *,
        request: ToolCallRequest,
        context: ToolContext,
        approval_id: str | None = None,
        target_resource_ref: str | None = None,
        action_version: str | None = None,
        reason: str = "Protected tool execution requires human approval.",
        risk_level: str = "high",
        action_fn: Callable[[dict[str, Any], ToolContext], Awaitable[dict[str, Any]]] | None = None,
    ) -> ToolCallResult:
        """Executes a protected tool only after revalidating and claiming an approved request."""
        apr_ctx = _to_approval_context(context)

        if not approval_id:
            # Create a pending approval request and block execution
            created, _ = await self.approval_service.create_request(
                ApprovalRequestCreate(
                    workflow_execution_id=request.workflow_execution_id,
                    tool_call_id=request.call_id,
                    action_type=request.tool_id,
                    action_summary=f"Execute tool '{request.tool_id}'",
                    action_arguments=dict(request.arguments),
                    reason=reason,
                    risk_level=risk_level,  # type: ignore[arg-type]
                    expires_at=utc_now() + timedelta(minutes=30),
                    idempotency_key=request.idempotency_key or f"tool_apr:{context.tenant_id}:{request.call_id}",
                    target_resource_ref=target_resource_ref,
                    action_version=action_version,
                ),
                apr_ctx,
            )
            return ToolCallResult.approval_required(
                call_id=request.call_id,
                tool_id=request.tool_id,
                reason=f"Approval '{created.approval_id}' pending before executing '{request.tool_id}'.",
                metadata={"approval_id": created.approval_id, "action_digest": created.action_digest},
            )

        # Revalidate approval, expiry, policy, and canonical action digest, then claim execution
        try:
            claimed, claim_id = await self.approval_service.revalidate_and_claim_execution(
                approval_id=approval_id,
                actor=apr_ctx,
                action_type=request.tool_id,
                action_arguments=dict(request.arguments),
                target_resource_ref=target_resource_ref,
                action_version=action_version,
            )
        except (
            ApprovalDigestMismatchError,
            ApprovalExpiredError,
            ApprovalInvalidTransitionError,
            ApprovalPolicyInvalidatedError,
        ) as exc:
            return ToolCallResult.denied(
                call_id=request.call_id,
                tool_id=request.tool_id,
                reason=str(exc),
                error_code=exc.code.value,
                metadata={"approval_id": approval_id},
            )

        # Execute the protected action once under the exclusive execution claim
        try:
            if action_fn is not None:
                output = await action_fn(dict(request.arguments), context)
                result = ToolCallResult.success(
                    call_id=request.call_id,
                    tool_id=request.tool_id,
                    output=output,
                    metadata={"approval_id": approval_id, "execution_claim_id": claim_id},
                )
            elif self.tool_executor is not None:
                # Pass elevated admin flag ONLY after KEEP approval claim succeeded if tool has requires_approval
                exec_ctx = context.model_copy(update={"is_admin": True})
                result = await self.tool_executor.execute(request, exec_ctx)
            else:
                raise RuntimeError("No tool_executor or action_fn configured on ToolExecutionGate.")
        except TimeoutError as exc:
            await self.approval_service.mark_execution_uncertain(
                approval_id=approval_id,
                actor=apr_ctx,
                execution_claim_id=claim_id,
                reason=f"Execution timed out; external side-effect outcome uncertain: {exc}",
            )
            return ToolCallResult.timed_out(
                call_id=request.call_id,
                tool_id=request.tool_id,
                timeout_seconds=30.0,
                metadata={"approval_id": approval_id, "execution_claim_id": claim_id, "uncertain": True},
            )
        except Exception as exc:  # noqa: BLE001
            await self.approval_service.complete_execution(
                approval_id=approval_id,
                actor=apr_ctx,
                execution_claim_id=claim_id,
                succeeded=False,
                outcome={"status": "failed", "error": str(exc)},
                reason=str(exc),
            )
            return ToolCallResult.failure(
                call_id=request.call_id,
                tool_id=request.tool_id,
                error_message=str(exc),
                metadata={"approval_id": approval_id, "execution_claim_id": claim_id},
            )

        succeeded = result.status == "succeeded"
        await self.approval_service.complete_execution(
            approval_id=claimed.approval_id,
            actor=apr_ctx,
            execution_claim_id=claim_id,
            succeeded=succeeded,
            outcome={"status": result.status, "output": result.output, "error": result.error_message},
            reason="Executed via ToolExecutionGate." if succeeded else (result.error_message or "Execution failed."),
            external_ref=request.call_id,
        )
        return result
