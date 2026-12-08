"""Phase 4.18 Member 4 — Agent Deployment, Versioning & Release Management Integration & QA Suite.

Proves all 10 Phase 4.18 Acceptance Checklist items (`devdocs/p4/p4.18.txt` Section 11)
and the 9-step Final Demonstration Scenario (`devdocs/p4/p4.18.txt` Section 13).
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.core.constants import UserRole
from backend.app.core.security import create_access_token
from backend.app.main import app


def _auth_headers(
    role: UserRole = UserRole.ORG_ADMIN,
    user_id: str | None = None,
    org_id: str | None = None,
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
    return {"Authorization": f"Bearer {token}"}


def test_phase4_18_final_demonstration_and_acceptance_checklist() -> None:
    """Walks through the 9-step Research Agent release lifecycle & 10 Acceptance Checklist items."""
    client = TestClient(app)
    org_id = str(uuid4())
    admin_headers = _auth_headers(role=UserRole.ORG_ADMIN, org_id=org_id)
    member_headers = _auth_headers(role=UserRole.MEMBER, org_id=org_id)
    other_tenant_headers = _auth_headers(role=UserRole.ORG_ADMIN, org_id=str(uuid4()))

    # 1. Register research-agent-1.0.0 as stable release & verify immutability
    r1_res = client.post(
        "/api/releases",
        headers=admin_headers,
        json={
            "agent_id": "research-agent",
            "version": "1.0.0",
            "prompt_text": "Retrieve documents and cite sources.",
            "config": {"temperature": 0.1},
            "tool_versions": ["knowledge.search@1.4.0"],
            "workflow_version": "financial-research-2.0.0",
        },
    )
    assert r1_res.status_code == 201, r1_res.text
    r1 = r1_res.json()["data"]
    assert r1["release_id"] == "research-agent-1.0.0"

    # Re-registering same version is rejected (immutable)
    dup_res = client.post(
        "/api/releases",
        headers=admin_headers,
        json={
            "agent_id": "research-agent",
            "version": "1.0.0",
            "prompt_text": "Mutated prompt",
            "config": {},
        },
    )
    assert dup_res.status_code == 409

    # 2. Register research-agent-1.1.0 with improved prompt -> different digest
    r2_res = client.post(
        "/api/releases",
        headers=admin_headers,
        json={
            "agent_id": "research-agent",
            "version": "1.1.0",
            "prompt_text": "Retrieve documents with strict evidence validation.",
            "config": {"temperature": 0.05},
            "tool_versions": ["knowledge.search@1.4.0"],
            "workflow_version": "financial-research-2.1.0",
        },
    )
    assert r2_res.status_code == 201
    r2 = r2_res.json()["data"]
    assert r2["artifact_digest"] != r1["artifact_digest"]

    # List versions of research-agent
    agent_rels = client.get("/api/agents/research-agent/releases", headers=admin_headers)
    assert agent_rels.status_code == 200
    assert len(agent_rels.json()["data"]) == 2

    # 3. Block promotion when mandatory security gate fails, then pass validation
    fail_val = client.post(
        f"/api/releases/{r2['release_id']}/validate",
        headers=admin_headers,
        json={
            "evaluation_run_id": "eval_run_11",
            "evaluation_score": 0.96,
            "security_passed": False,
        },
    )
    assert fail_val.status_code == 200
    assert fail_val.json()["data"]["status"] == "failed"

    blocked_staging = client.post(
        "/api/deployments",
        headers=admin_headers,
        json={
            "target_id": "research-agent",
            "environment": "staging",
            "release_id": r2["release_id"],
            "strategy": "all_at_once",
        },
    )
    assert blocked_staging.status_code == 422

    # Validate both r1 and r2 cleanly
    assert client.post(
        f"/api/releases/{r1['release_id']}/validate",
        headers=admin_headers,
        json={"evaluation_run_id": "eval_10", "evaluation_score": 0.92, "security_passed": True},
    ).status_code == 200
    assert client.post(
        f"/api/releases/{r2['release_id']}/validate",
        headers=admin_headers,
        json={"evaluation_run_id": "eval_11", "evaluation_score": 0.95, "security_passed": True},
    ).status_code == 200

    # 4. Deploy 1.1.0 to staging
    stg_res = client.post(
        "/api/deployments",
        headers=admin_headers,
        json={
            "target_id": "research-agent",
            "environment": "staging",
            "release_id": r2["release_id"],
            "strategy": "all_at_once",
        },
    )
    assert stg_res.status_code == 201
    assert stg_res.json()["data"]["status"] == "active"

    # 5. Production requires approval; with approval, start canary rollout (5%)
    unapproved_prod = client.post(
        "/api/deployments",
        headers=admin_headers,
        json={
            "target_id": "research-agent",
            "environment": "production",
            "release_id": r2["release_id"],
            "previous_release_id": r1["release_id"],
            "strategy": "canary",
        },
    )
    assert unapproved_prod.status_code == 403

    prod_res = client.post(
        "/api/deployments",
        headers=admin_headers,
        json={
            "target_id": "research-agent",
            "environment": "production",
            "release_id": r2["release_id"],
            "previous_release_id": r1["release_id"],
            "strategy": "canary",
            "approval_id": "appr_prod_110",
        },
    )
    assert prod_res.status_code == 201
    prod_dep = prod_res.json()["data"]
    dep_id = prod_dep["deployment_id"]
    assert prod_dep["rollout_percentage"] == 5

    # Promote canary 5% -> 25% with optimistic revision check; stale revision causes 409
    stale_prom = client.post(
        f"/api/deployments/{dep_id}/promote",
        headers=admin_headers,
        json={"expected_revision": 99},
    )
    assert stale_prom.status_code == 409

    prom_ok = client.post(
        f"/api/deployments/{dep_id}/promote",
        headers=admin_headers,
        json={"expected_revision": 1},
    )
    assert prom_ok.status_code == 200
    assert prom_ok.json()["data"]["rollout_percentage"] == 25

    # 6. Simulate citation-quality regression -> rollout automatically pauses with incident reference
    reg_res = client.post(
        f"/api/deployments/{dep_id}/health",
        headers=admin_headers,
        json={
            "error_rate": 0.03,
            "citation_accuracy": 0.65,
            "p95_latency_ms": 950.0,
            "sample_size": 40,
            "incident_id": "inc_citation_reg_01",
            "auto_pause_on_regression": True,
        },
    )
    assert reg_res.status_code == 200
    assert reg_res.json()["data"]["health_check"]["healthy"] is False
    assert reg_res.json()["data"]["deployment"]["status"] == "paused"

    # 7. Roll back to stable 1.0.0
    rb_res = client.post(
        f"/api/deployments/{dep_id}/rollback",
        headers=admin_headers,
        json={},
    )
    assert rb_res.status_code == 200
    assert rb_res.json()["data"]["status"] == "rolled_back"
    assert rb_res.json()["data"]["release_id"] == r1["release_id"]

    # 8. Execution pinning resolves to stable 1.0.0
    pin_res = client.post(
        f"/api/deployments/{dep_id}/pin-execution",
        headers=admin_headers,
        json={"execution_key": "exec-trace-001"},
    )
    assert pin_res.status_code == 200
    assert pin_res.json()["data"]["agent_release_id"] == r1["release_id"]

    # 9. Inspect retained deployment history & incident reference
    hist_res = client.get(f"/api/deployments/{dep_id}/health", headers=admin_headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()["data"]["revisions"]) >= 4
    assert hist_res.json()["data"]["health_checks"][0]["incident_id"] == "inc_citation_reg_01"

    # Checklist #10: RBAC & tenant isolation
    assert (
        client.post(
            f"/api/deployments/{dep_id}/rollback",
            headers=member_headers,
            json={},
        ).status_code
        == 403
    )
    assert (
        client.get(f"/api/deployments/{dep_id}", headers=other_tenant_headers).status_code == 404
    )
