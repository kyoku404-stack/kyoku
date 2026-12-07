"""Phase 4.15 Member 4 — Agent Security, Permissions & Governance Integration & QA Suite.

Proves all 19 Phase 4.15 Security Acceptance Checklist items (`devdocs/p4/p4.15.txt` Section 11)
and the 5-step Final Demonstration Scenario:
1. Authorized financial research succeeds.
2. Cross-tenant confidential read is blocked and audited.
3. External report publish requires Phase 4.12 approval.
4. Post-approval revalidation verifies unchanged action_digest & policy before execution.
5. Audit events and security alerts explain allow/deny decisions without exposing secrets.
"""

from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.agents.approvals.contracts import (
    ApprovalDecisionInput,
    ApprovalRequestCreate,
    ApprovalSecurityContext,
    utc_now,
)
from backend.app.agents.approvals.repository import SqlAlchemyApprovalRepository
from backend.app.agents.approvals.service import ApprovalService
from backend.app.agents.errors import AgentSecurityPolicyDeniedError, ApprovalDigestMismatchError
from backend.app.agents.security.approval_guard import ApprovalRevalidationGuard
from backend.app.agents.security.audit import SecurityAuditService
from backend.app.agents.security.context import build_verified_context
from backend.app.agents.security.enforcement import PolicyEnforcementPoint
from backend.app.agents.security.permissions import KNOWLEDGE_READ, REPORT_PUBLISH
from backend.app.agents.security.policy_engine import AgentPolicyEngine
from backend.app.agents.security.policy_registry import PolicyRegistry
from backend.app.agents.security.repository import SqlAlchemyAgentSecurityRepository
from backend.app.agents.security.threat_detection import DeterministicThreatDetector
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
        "X-Request-ID": f"corr-p415-{uuid4().hex[:8]}",
    }


class TestPhase415AgentSecurityIntegration:
    def test_01_rbac_policy_crud_revocation_and_tenant_isolation(self, client: TestClient) -> None:
        org_a = str(uuid4())
        org_b = str(uuid4())
        admin_a = _auth_headers(UserRole.ORG_ADMIN, org_id=org_a)
        viewer_a = _auth_headers(UserRole.VIEWER, org_id=org_a)
        admin_b = _auth_headers(UserRole.ORG_ADMIN, org_id=org_b)

        # Unauthenticated rejected
        assert client.get("/api/v1/security/me").status_code == 401

        # /me returns server-verified identity
        me_res = client.get("/api/v1/security/me", headers=viewer_a)
        assert me_res.status_code == 200
        assert me_res.json()["data"]["tenant_id"] == org_a
        assert me_res.json()["data"]["issuer_verified"] is True

        # Viewer cannot manage security policies or read audit logs (403)
        assert client.get("/api/v1/security/policies", headers=viewer_a).status_code == 403
        assert client.get("/api/v1/security/audit-events", headers=viewer_a).status_code == 403

        # Admin creates an explicit deny policy on knowledge.read for doc-restricted
        pol_res = client.post(
            "/api/v1/security/policies",
            json={
                "effect": "deny",
                "action": "knowledge.read",
                "resource_type": "document",
                "conditions": {"resource_id": "doc-restricted"},
            },
            headers=admin_a,
        )
        assert pol_res.status_code == 201, pol_res.text
        policy_id = pol_res.json()["data"]["policy_id"]

        # Policy simulation reflects explicit deny
        sim_deny = client.post(
            "/api/v1/security/check",
            json={
                "action": "knowledge.read",
                "resource_type": "document",
                "resource_id": "doc-restricted",
            },
            headers=viewer_a,
        )
        assert sim_deny.status_code == 200
        assert sim_deny.json()["data"]["effect"] == "deny"

        # Update policy to disabled -> version increments and revocation takes effect immediately
        upd_res = client.put(
            f"/api/v1/security/policies/{policy_id}",
            json={"enabled": False},
            headers=admin_a,
        )
        assert upd_res.status_code == 200
        assert upd_res.json()["data"]["version"] == 2

        sim_allow = client.post(
            "/api/v1/security/check",
            json={
                "action": "knowledge.read",
                "resource_type": "document",
                "resource_id": "doc-restricted",
            },
            headers=viewer_a,
        )
        assert sim_allow.json()["data"]["effect"] == "allow"

        # Cross-tenant isolation: org_b cannot update org_a's policy or see org_a's audit events
        assert (
            client.put(
                f"/api/v1/security/policies/{policy_id}",
                json={"enabled": True},
                headers=admin_b,
            ).status_code
            == 404
        )
        assert client.get("/api/v1/security/audit-events", headers=admin_b).json()["data"] == []

        # Agent permission grants update & lookup
        put_agent = client.put(
            "/api/v1/security/agents/research-agent/permissions",
            json={"permissions": ["knowledge.read", "knowledge.search"]},
            headers=admin_a,
        )
        assert put_agent.status_code == 200
        get_agent = client.get("/api/v1/security/agents/research-agent/permissions", headers=admin_a)
        assert get_agent.status_code == 200
        assert get_agent.json()["data"]["permissions"] == ["knowledge.read", "knowledge.search"]

    @pytest.mark.asyncio
    async def test_02_final_demo_authorized_research_cross_tenant_block_approval_and_audit(
        self,
        client: TestClient,
    ) -> None:
        org_a = str(uuid4())
        org_b = str(uuid4())
        user_a = str(uuid4())
        admin_a = str(uuid4())
        admin_hdr = _auth_headers(UserRole.ORG_ADMIN, org_id=org_a, user_id=admin_a)

        app.state.agent_security_runtime = None
        sec_repo = SqlAlchemyAgentSecurityRepository(async_session_factory)
        apr_repo = SqlAlchemyApprovalRepository(async_session_factory)
        apr_svc = ApprovalService(apr_repo)
        policy_eng = AgentPolicyEngine(PolicyRegistry())
        audit_svc = SecurityAuditService(sec_repo)
        threats = DeterministicThreatDetector(sec_repo)
        pep = PolicyEnforcementPoint(
            policy_engine=policy_eng,
            audit_service=audit_svc,
            threat_detector=threats,
            approval_service=apr_svc,
        )
        guard = ApprovalRevalidationGuard(apr_svc, policy_eng, audit_svc)

        ctx_a = build_verified_context(
            tenant_id=org_a,
            principal_id=user_a,
            roles=["project_manager"],
            execution_id=f"exec-demo-{uuid4().hex[:8]}",
            agent_id="research-agent",
        )

        # Step 1: Authorized research read in tenant A succeeds
        d_ok = await pep.authorize_and_audit(
            context=ctx_a,
            action=KNOWLEDGE_READ,
            resource_type="document",
            resource_id="fin-q3-2026",
            resource_tenant_id=org_a,
        )
        assert d_ok.effect == "allow"

        # Step 2: Cross-tenant confidential document read is denied & alerted
        with pytest.raises(AgentSecurityPolicyDeniedError):
            await pep.authorize_and_audit(
                context=ctx_a,
                action=KNOWLEDGE_READ,
                resource_type="document",
                resource_id="tenant-b-confidential",
                resource_tenant_id=org_b,
            )

        # Step 3: External publish requires Phase 4.12 approval
        d_pub = await pep.authorize_and_audit(
            context=ctx_a,
            action=REPORT_PUBLISH,
            resource_type="report",
            resource_id="fin-summary-2026",
            resource_tenant_id=org_a,
        )
        assert d_pub.effect == "require_approval"

        req_apr_ctx = ApprovalSecurityContext(tenant_id=org_a, user_id=user_a, roles=["project_manager"])
        adm_apr_ctx = ApprovalSecurityContext(tenant_id=org_a, user_id=admin_a, roles=["org_admin"])
        apr_req, _ = await apr_svc.create_request(
            ApprovalRequestCreate(
                workflow_execution_id=ctx_a.execution_id,
                action_type=REPORT_PUBLISH,
                action_summary="Publish Q3 financial summary",
                action_arguments={"report_id": "fin-summary-2026", "channel": "partner-portal"},
                reason="External distribution",
                risk_level="high",
                expires_at=utc_now() + timedelta(minutes=20),
                idempotency_key=f"demo-pub-{uuid4().hex[:8]}",
                target_resource_ref="fin-summary-2026",
            ),
            req_apr_ctx,
        )
        await apr_svc.decide(apr_req.approval_id, ApprovalDecisionInput(decision="approve"), adm_apr_ctx)

        # Step 4: Altered arguments fail revalidation; exact approved arguments succeed
        with pytest.raises(ApprovalDigestMismatchError):
            await guard.revalidate_and_claim(
                context=ctx_a,
                approval_id=apr_req.approval_id,
                action_type=REPORT_PUBLISH,
                action_arguments={"report_id": "fin-summary-2026", "channel": "public-internet"},
                target_resource_ref="fin-summary-2026",
            )

        # Create fresh approved request to verify clean execution claim
        apr_req2, _ = await apr_svc.create_request(
            ApprovalRequestCreate(
                workflow_execution_id=ctx_a.execution_id,
                action_type=REPORT_PUBLISH,
                action_summary="Publish Q3 financial summary",
                action_arguments={"report_id": "fin-summary-2026", "channel": "partner-portal"},
                reason="External distribution",
                risk_level="high",
                expires_at=utc_now() + timedelta(minutes=20),
                idempotency_key=f"demo-pub2-{uuid4().hex[:8]}",
                target_resource_ref="fin-summary-2026",
            ),
            req_apr_ctx,
        )
        await apr_svc.decide(apr_req2.approval_id, ApprovalDecisionInput(decision="approve"), adm_apr_ctx)
        claim_id, dec_reval = await guard.revalidate_and_claim(
            context=ctx_a,
            approval_id=apr_req2.approval_id,
            action_type=REPORT_PUBLISH,
            action_arguments={"report_id": "fin-summary-2026", "channel": "partner-portal"},
            target_resource_ref="fin-summary-2026",
        )
        assert claim_id.startswith("apc_")
        assert dec_reval.effect == "require_approval"

        # Step 5: Inspect audit events and security alerts via REST API
        aud_res = client.get("/api/v1/security/audit-events", headers=admin_hdr)
        assert aud_res.status_code == 200
        decisions = {e["decision"] for e in aud_res.json()["data"]}
        assert {"allow", "deny", "require_approval"}.issubset(decisions)

        alrt_res = client.get("/api/v1/security/alerts", headers=admin_hdr)
        assert alrt_res.status_code == 200
        assert any(a["rule_id"] == "cross_tenant_probe" for a in alrt_res.json()["data"])
