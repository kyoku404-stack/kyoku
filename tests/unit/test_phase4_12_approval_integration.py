"""KEEP Phase 4.12 Member 3 Unit Tests — Workflow Pause/Resume, Execution Gate & Restart Recovery."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.app.agents.approvals.contracts import (
    ApprovalDecisionInput,
    ApprovalSecurityContext,
)
from backend.app.agents.approvals.repository import (
    InMemoryApprovalRepository,
    SqlAlchemyApprovalRepository,
)
from backend.app.agents.approvals.service import ApprovalService
from backend.app.agents.tools.contracts import ToolCallRequest, ToolContext
from backend.app.agents.tools.execution_gate import ToolExecutionGate
from backend.app.agents.workflows.approval_gate import WorkflowApprovalCoordinator
from backend.app.db.base import Base


def _ctx(user_id: str, roles: list[str], tenant_id: str = "tenant-w") -> ApprovalSecurityContext:
    return ApprovalSecurityContext(
        tenant_id=tenant_id,
        user_id=user_id,
        roles=roles,
        permissions=["agent:read", "agent:invoke", "agent:manage", "tool:execute"],
    )


@pytest.mark.asyncio
async def test_workflow_pause_resume_rejection_and_no_duplicate_execution() -> None:
    repo = InMemoryApprovalRepository()
    svc = ApprovalService(repo)
    coordinator = WorkflowApprovalCoordinator(svc)
    requester = _ctx("agent-user", ["member"])
    reviewer = _ctx("lead-user", ["org_admin"])

    state = {
        "workflow_execution_id": "wf-exec-1",
        "action_type": "knowledge.update_summary",
        "action_arguments": {"document_id": "doc-policy-1", "summary_version": 8},
        "target_resource_ref": "doc-policy-1",
        "action_version": "8",
        "risk_level": "high",
        "reason": "Policy document updated in Phase 4.11.",
    }

    # 1. First pass creates pending approval and pauses workflow
    paused = await coordinator.evaluate_or_pause(state=state, context=requester)
    assert paused["approval_required"] is True
    assert paused["action_authorized"] is False
    approval_id = paused["approval_id"]

    # 2. Still pending while unapproved
    still_paused = await coordinator.evaluate_or_pause(state=paused, context=requester)
    assert still_paused["approval_required"] is True
    assert still_paused["action_authorized"] is False

    # 3. Approve -> gate authorizes execution
    await svc.decide(approval_id, ApprovalDecisionInput(decision="approve", comment="Looks good"), reviewer)
    resumed = await coordinator.evaluate_or_pause(state=paused, context=requester)
    assert resumed["approval_required"] is False
    assert resumed["action_authorized"] is True

    # 4. Execute through ToolExecutionGate once; second attempt cannot re-execute
    exec_counter = 0

    async def _protected_update(args: dict, _ctx_tool: ToolContext) -> dict:
        nonlocal exec_counter
        exec_counter += 1
        return {"updated": args["document_id"], "version": args["summary_version"]}

    gate = ToolExecutionGate(svc)
    tool_req = ToolCallRequest(
        call_id="call-1",
        tool_id="knowledge.update_summary",
        arguments={"document_id": "doc-policy-1", "summary_version": 8},
        workflow_execution_id="wf-exec-1",
    )
    tool_ctx = ToolContext(
        tenant_id="tenant-w",
        user_id="agent-user",
        roles=["member"],
    )

    res1 = await gate.execute_with_approval(
        request=tool_req,
        context=tool_ctx,
        approval_id=approval_id,
        target_resource_ref="doc-policy-1",
        action_version="8",
        action_fn=_protected_update,
    )
    assert res1.status == "succeeded"
    assert exec_counter == 1

    # Duplicate resume / replay must be denied and NOT increment exec_counter
    res2 = await gate.execute_with_approval(
        request=tool_req,
        context=tool_ctx,
        approval_id=approval_id,
        target_resource_ref="doc-policy-1",
        action_version="8",
        action_fn=_protected_update,
    )
    assert res2.status == "denied"
    assert exec_counter == 1


@pytest.mark.asyncio
async def test_worker_restart_recovery_and_uncertain_reconciliation() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    requester = _ctx("user-1", ["member"])
    reviewer = _ctx("admin-1", ["org_admin"])

    # Worker instance 1 creates approval and pauses
    svc1 = ApprovalService(SqlAlchemyApprovalRepository(session_factory))
    coord1 = WorkflowApprovalCoordinator(svc1)
    paused = await coord1.evaluate_or_pause(
        state={
            "workflow_execution_id": "wf-restart-1",
            "action_type": "external_publish",
            "action_arguments": {"brief_id": "br-9"},
            "risk_level": "critical",
            "reason": "External publish",
        },
        context=requester,
    )
    approval_id = paused["approval_id"]

    # Simulated worker restart: fresh repository + service pointing at same DB
    svc2 = ApprovalService(SqlAlchemyApprovalRepository(session_factory))
    await svc2.decide(approval_id, ApprovalDecisionInput(decision="approve"), reviewer)

    gate = ToolExecutionGate(svc2)

    async def _timeout_tool(_args: dict, _ctx_tool: ToolContext) -> dict:
        raise TimeoutError("Upstream external API timed out after sending request.")

    res = await gate.execute_with_approval(
        request=ToolCallRequest(
            call_id="call-timeout-1",
            tool_id="external_publish",
            arguments={"brief_id": "br-9"},
            workflow_execution_id="wf-restart-1",
        ),
        context=ToolContext(tenant_id="tenant-w", user_id="user-1", roles=["member"]),
        approval_id=approval_id,
        action_fn=_timeout_tool,
    )
    assert res.status == "timed_out"

    link = await svc2.repository.get_execution_link(approval_id, "tenant-w")
    assert link is not None
    assert link.reconciliation_status == "uncertain"

    # Reconcile uncertain outcome safely without re-executing
    reconciled = await svc2.reconcile_uncertain_execution(
        approval_id=approval_id,
        actor=reviewer,
        external_confirmed=True,
        external_ref="ext-tx-999",
        outcome={"confirmed": True},
    )
    assert reconciled.status == "executed"
    link_after = await svc2.repository.get_execution_link(approval_id, "tenant-w")
    assert link_after is not None
    assert link_after.reconciliation_status == "reconciled"
    assert link_after.external_ref == "ext-tx-999"

    # Also verify rejection path stops workflow cleanly
    svc3 = ApprovalService(SqlAlchemyApprovalRepository(session_factory))
    coord3 = WorkflowApprovalCoordinator(svc3)
    rej_paused = await coord3.evaluate_or_pause(
        state={
            "workflow_execution_id": "wf-reject-1",
            "action_type": "external_publish",
            "action_arguments": {"brief_id": "br-10"},
            "risk_level": "high",
            "reason": "External publish 2",
        },
        context=requester,
    )
    await svc3.decide(
        rej_paused["approval_id"],
        ApprovalDecisionInput(decision="reject", comment="Not ready"),
        reviewer,
    )
    stopped = await coord3.evaluate_or_pause(state=rej_paused, context=requester)
    assert stopped["action_authorized"] is False
    assert stopped["stop_reason"] == "human_rejected"

    await engine.dispose()
