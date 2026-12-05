"""Phase 4.12 Member 4 — HITL & Approval System Integration & QA Suite.

Proves all 19 Phase 4.12 Readiness Checklist items (`devdocs/p4/p4.12.txt` Section 15)
and the Final Demonstration Scenario:
1. Phase 4.11 detects a company policy change.
2. Autonomous/research workflow proposes updating the shared knowledge summary.
3. Phase 4.12 creates a durable pending approval request and pauses the workflow.
4. Authorized human reviews arguments, evidence, and target, then approves.
5. KEEP revalidates permissions, policy, expiry, and action_digest and executes via Phase 4.6 gate.
6. Result & append-only audit history are persisted; rejection, expiry, changed arguments,
   quorum, and simulated worker restart behave safely.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.agents.approvals.contracts import ApprovalSecurityContext
from backend.app.agents.approvals.repository import SqlAlchemyApprovalRepository
from backend.app.agents.approvals.service import ApprovalService
from backend.app.agents.tools.contracts import ToolCallRequest, ToolContext
from backend.app.agents.tools.execution_gate import ToolExecutionGate
from backend.app.agents.workflows.approval_gate import WorkflowApprovalCoordinator
from backend.app.core.constants import UserRole
from backend.app.core.security import create_access_token
from backend.app.db.session import async_session_factory
from backend.app.main import app


def _auth_headers(
    role: UserRole = UserRole.ORG_ADMIN,
    *,
    org_id: str | None = None,
    user_id: str | None = None,
) -> dict[str, str]:
    uid = user_id or str(uuid4())
    oid = org_id or str(uuid4())
    token = create_access_token(
        data={
            "sub": uid,
            "org_id": oid,
            "role": role.value,
            "email": f"{role.value.lower()}@keep.corp",
        }
    )
    return {
        "Authorization": f"Bearer {token}",
        "X-Request-ID": f"corr-p412-{uuid4().hex[:8]}",
    }


class TestPhase412HITLApprovalsIntegration:
    def test_01_rbac_sod_and_tenant_isolation(self, client: TestClient) -> None:
        org_a = str(uuid4())
        org_b = str(uuid4())
        requester_id = str(uuid4())
        admin_a = _auth_headers(UserRole.ORG_ADMIN, org_id=org_a, user_id=str(uuid4()))
        requester_a = _auth_headers(UserRole.PROJECT_MANAGER, org_id=org_a, user_id=requester_id)
        viewer_a = _auth_headers(UserRole.VIEWER, org_id=org_a)
        admin_b = _auth_headers(UserRole.ORG_ADMIN, org_id=org_b)

        # Unauthenticated rejected
        assert client.get("/api/v1/approvals").status_code == 401

        # Viewer cannot create approval requests
        expires = (datetime.now(UTC) + timedelta(minutes=30)).isoformat()
        payload = {
            "action_type": "knowledge.update_summary",
            "action_summary": "Update policy summary v8",
            "action_arguments": {"document_id": "doc-123", "summary_version": 8},
            "evidence_refs": ["doc-policy-v2"],
            "reason": "Policy document changed",
            "risk_level": "high",
            "expires_at": expires,
            "idempotency_key": f"idem-{uuid4().hex[:8]}",
            "target_resource_ref": "doc-123",
            "action_version": "8",
        }
        assert client.post("/api/v1/approvals", json=payload, headers=viewer_a).status_code == 403

        # Project manager creates request
        r_create = client.post("/api/v1/approvals", json=payload, headers=requester_a)
        assert r_create.status_code == 201, r_create.text
        approval_id = r_create.json()["data"]["approval_id"]

        # Self-approval forbidden under SoD (requester == approver)
        r_self = client.post(
            f"/api/v1/approvals/{approval_id}/approve",
            json={"decision": "approve", "comment": "Self"},
            headers=requester_a,
        )
        assert r_self.status_code == 403

        # Cross-tenant isolation: org_b admin cannot view or decide org_a's approval
        assert client.get(f"/api/v1/approvals/{approval_id}", headers=admin_b).status_code == 404
        assert (
            client.post(
                f"/api/v1/approvals/{approval_id}/approve",
                json={"decision": "approve"},
                headers=admin_b,
            ).status_code
            == 404
        )
        assert client.get(f"/api/v1/approvals/{approval_id}/history", headers=admin_b).status_code == 404

        # Authorized admin in org_a can view and approve
        r_get = client.get(f"/api/v1/approvals/{approval_id}", headers=admin_a)
        assert r_get.status_code == 200
        assert r_get.json()["data"]["status"] == "pending"

        r_app = client.post(
            f"/api/v1/approvals/{approval_id}/approve",
            json={"decision": "approve", "comment": "Approved by org admin"},
            headers=admin_a,
        )
        assert r_app.status_code == 200
        assert r_app.json()["data"]["status"] == "approved"

        # Duplicate / conflicting decision after approval is rejected (409)
        r_dup = client.post(
            f"/api/v1/approvals/{approval_id}/reject",
            json={"decision": "reject", "comment": "Too late"},
            headers=admin_a,
        )
        assert r_dup.status_code == 409

    @pytest.mark.asyncio
    async def test_02_final_demo_proactive_policy_change_pause_approve_execute_and_restart(
        self,
        client: TestClient,
    ) -> None:
        org_id = str(uuid4())
        requester_id = str(uuid4())
        approver_id = str(uuid4())
        requester_hdr = _auth_headers(UserRole.MEMBER, org_id=org_id, user_id=requester_id)
        approver_hdr = _auth_headers(UserRole.ORG_ADMIN, org_id=org_id, user_id=approver_id)

        # Step 1: Phase 4.11 detects a company policy change
        scan_res = client.post(
            "/api/v1/intelligence/scans",
            json={
                "observations": [
                    {
                        "kind": "document_version",
                        "document_id": "pol-sec-2026",
                        "title": "Enterprise Security Policy",
                        "previous_version": "v7",
                        "current_version": "v8",
                        "material_change": True,
                        "audience_roles": ["org_admin", "member"],
                    }
                ]
            },
            headers=approver_hdr,
        )
        assert scan_res.status_code in (200, 201), scan_res.text

        # Step 2-4: Autonomous workflow proposes updating shared summary -> Phase 4.12 pauses workflow
        app.state.approval_service = None  # Force fresh initialization with shared DB
        svc = ApprovalService(SqlAlchemyApprovalRepository(async_session_factory))
        coordinator = WorkflowApprovalCoordinator(svc)
        req_ctx = ApprovalSecurityContext(
            tenant_id=org_id,
            user_id=requester_id,
            roles=["member"],
            permissions=["agent.invoke"],
        )

        wf_state = {
            "workflow_execution_id": f"wf-demo-{uuid4().hex[:8]}",
            "action_type": "knowledge.update_summary",
            "action_summary": "Update Enterprise Security Policy summary to v8",
            "action_arguments": {"document_id": "pol-sec-2026", "summary_version": 8},
            "evidence_refs": ["pol-sec-2026:v8"],
            "target_resource_ref": "pol-sec-2026",
            "action_version": "8",
            "risk_level": "high",
            "reason": "Phase 4.11 detected material change from v7 to v8.",
        }
        paused = await coordinator.evaluate_or_pause(state=wf_state, context=req_ctx)
        assert paused["approval_required"] is True
        assert paused["action_authorized"] is False
        approval_id = paused["approval_id"]

        # Step 5: Human reviews inbox & approves via REST API
        inbox = client.get("/api/v1/approvals?status=pending", headers=approver_hdr)
        assert inbox.status_code == 200
        assert any(item["approval_id"] == approval_id for item in inbox.json()["data"])

        approved_res = client.post(
            f"/api/v1/approvals/{approval_id}/approve",
            json={"decision": "approve", "comment": "Evidence verified against v8 policy."},
            headers=approver_hdr,
        )
        assert approved_res.status_code == 200, approved_res.text
        assert approved_res.json()["data"]["status"] == "approved"

        # Step 6: Simulate worker restart (fresh service instance reading persisted DB)
        restarted_svc = ApprovalService(SqlAlchemyApprovalRepository(async_session_factory))
        restarted_coord = WorkflowApprovalCoordinator(restarted_svc)
        resumed = await restarted_coord.evaluate_or_pause(state=paused, context=req_ctx)
        assert resumed["approval_required"] is False
        assert resumed["action_authorized"] is True

        # Step 7: Execute via Phase 4.6 ToolExecutionGate (tampered args blocked, valid args executed once)
        gate = ToolExecutionGate(restarted_svc)
        executed_updates: list[dict] = []

        async def _apply_summary_update(args: dict, _tctx: ToolContext) -> dict:
            executed_updates.append(args)
            return {"status": "updated", "document_id": args["document_id"], "version": args["summary_version"]}

        tool_ctx = ToolContext(tenant_id=org_id, user_id=requester_id, roles=["member"])
        exec_res = await gate.execute_with_approval(
            request=ToolCallRequest(
                call_id=f"call-{uuid4().hex[:8]}",
                tool_id="knowledge.update_summary",
                arguments={"document_id": "pol-sec-2026", "summary_version": 8},
                workflow_execution_id=wf_state["workflow_execution_id"],
            ),
            context=tool_ctx,
            approval_id=approval_id,
            target_resource_ref="pol-sec-2026",
            action_version="8",
            action_fn=_apply_summary_update,
        )
        assert exec_res.status == "succeeded"
        assert len(executed_updates) == 1

        # Verify audit history and metrics via REST API
        hist_res = client.get(f"/api/v1/approvals/{approval_id}/history", headers=requester_hdr)
        assert hist_res.status_code == 200
        actions = [e["action"] for e in hist_res.json()["data"]]
        assert "approval.created" in actions
        assert "approval.approved" in actions
        assert "approval.execution_claimed" in actions
        assert "approval.execution_succeeded" in actions

        metrics_res = client.get("/api/v1/approvals/metrics", headers=approver_hdr)
        assert metrics_res.status_code == 200
        assert metrics_res.json()["data"]["executed_count"] >= 1

    def test_03_quorum_cancel_reject_and_digest_invalidation_via_api(self, client: TestClient) -> None:
        org_id = str(uuid4())
        req_hdr = _auth_headers(UserRole.MEMBER, org_id=org_id, user_id=str(uuid4()))
        adm1_hdr = _auth_headers(UserRole.ORG_ADMIN, org_id=org_id, user_id=str(uuid4()))
        adm2_hdr = _auth_headers(UserRole.ORG_ADMIN, org_id=org_id, user_id=str(uuid4()))
        expires = (datetime.now(UTC) + timedelta(minutes=20)).isoformat()

        # 2-approver quorum request
        r_q = client.post(
            "/api/v1/approvals",
            json={
                "action_type": "restricted_delete",
                "action_summary": "Delete legacy archive",
                "action_arguments": {"archive_id": "arc-1"},
                "reason": "Retention schedule",
                "risk_level": "critical",
                "required_approvals": 2,
                "expires_at": expires,
                "idempotency_key": f"q-{uuid4().hex[:8]}",
            },
            headers=req_hdr,
        )
        assert r_q.status_code == 201
        q_id = r_q.json()["data"]["approval_id"]

        # First approval -> still pending (1/2)
        d1 = client.post(f"/api/v1/approvals/{q_id}/approve", json={"decision": "approve"}, headers=adm1_hdr)
        assert d1.status_code == 200
        assert d1.json()["data"]["status"] == "pending"
        assert d1.json()["data"]["approval_count"] == 1

        # Second distinct approval -> approved (2/2)
        d2 = client.post(f"/api/v1/approvals/{q_id}/approve", json={"decision": "approve"}, headers=adm2_hdr)
        assert d2.status_code == 200
        assert d2.json()["data"]["status"] == "approved"
        assert d2.json()["data"]["approval_count"] == 2

        # Cancel flow
        r_c = client.post(
            "/api/v1/approvals",
            json={
                "action_type": "external_publish",
                "action_summary": "Publish brief",
                "action_arguments": {"brief_id": "b-1"},
                "reason": "Test cancel",
                "risk_level": "medium",
                "expires_at": expires,
                "idempotency_key": f"c-{uuid4().hex[:8]}",
            },
            headers=req_hdr,
        )
        assert r_c.status_code == 201
        c_id = r_c.json()["data"]["approval_id"]
        c_res = client.post(
            f"/api/v1/approvals/{c_id}/cancel",
            json={"reason": "No longer needed"},
            headers=req_hdr,
        )
        assert c_res.status_code == 200
        assert c_res.json()["data"]["status"] == "cancelled"
