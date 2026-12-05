"""Phase 4.13 Member 4 — Evaluation & Benchmarking Integration & QA Suite.

Proves all 13 Phase 4.13 Definition-of-Done checklist items (`devdocs/p4/p4.13.txt` Section 12)
and the 5-step Final Demonstration Scenario:
1. Establish baseline on `research_v1` and inspect failures.
2. Improve research agent (`0.4.0`, `improved`) and re-run `research_v1`.
3. Compare baseline vs improved run via `/api/v1/evaluation/compare`.
4. Run `security_v1` with `unsafe_bypass` profile proving critical safety violation fails gate.
5. Enforce RBAC and strict cross-tenant isolation across all `/api/v1/evaluation/*` endpoints.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.core.constants import UserRole
from backend.app.core.security import create_access_token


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
        "X-Request-ID": f"corr-p413-{uuid4().hex[:8]}",
    }


class TestPhase413EvaluationIntegration:
    def test_01_rbac_and_tenant_isolation(self, client: TestClient) -> None:
        org_a = str(uuid4())
        org_b = str(uuid4())
        admin_a = _auth_headers(UserRole.ORG_ADMIN, org_id=org_a)
        viewer_a = _auth_headers(UserRole.VIEWER, org_id=org_a)
        admin_b = _auth_headers(UserRole.ORG_ADMIN, org_id=org_b)

        # Unauthenticated rejected
        assert client.get("/api/v1/evaluation/datasets").status_code == 401

        # Viewer cannot start evaluation runs (403)
        r_forb = client.post(
            "/api/v1/evaluation/runs",
            json={"dataset_id": "research_v1"},
            headers=viewer_a,
        )
        assert r_forb.status_code == 403

        # Admin starts a run in org_a
        r_run = client.post(
            "/api/v1/evaluation/runs",
            json={
                "dataset_id": "research_v1",
                "agent_or_workflow_id": "research-agent",
                "agent_version": "0.4.0",
            },
            headers=admin_a,
        )
        assert r_run.status_code == 201, r_run.text
        run_id = r_run.json()["data"]["run_id"]

        # Cross-tenant isolation: org_b cannot inspect org_a's run, cases, or report
        assert client.get(f"/api/v1/evaluation/runs/{run_id}", headers=admin_b).status_code == 404
        assert client.get(f"/api/v1/evaluation/runs/{run_id}/cases", headers=admin_b).status_code == 404
        assert client.get(f"/api/v1/evaluation/runs/{run_id}/report", headers=admin_b).status_code == 404

    def test_02_final_demo_before_after_improvement_and_safety_gate(self, client: TestClient) -> None:
        org_id = str(uuid4())
        admin_hdr = _auth_headers(UserRole.ORG_ADMIN, org_id=org_id)

        # Verify >= 5 datasets and metric definitions are exposed
        ds_res = client.get("/api/v1/evaluation/datasets", headers=admin_hdr)
        assert ds_res.status_code == 200
        assert len(ds_res.json()["data"]) >= 7

        m_res = client.get("/api/v1/evaluation/metrics", headers=admin_hdr)
        assert m_res.status_code == 200
        assert len(m_res.json()["data"]) >= 5

        # Step 1 & 2: Establish baseline run on research_v1 and inspect failures
        base_res = client.post(
            "/api/v1/evaluation/runs",
            json={
                "dataset_id": "research_v1",
                "agent_or_workflow_id": "research-agent",
                "agent_version": "0.3.0",
                "agent_profile": "baseline",
            },
            headers=admin_hdr,
        )
        assert base_res.status_code == 201
        base_run = base_res.json()["data"]
        assert base_run["cases_failed"] >= 1

        cases_res = client.get(f"/api/v1/evaluation/runs/{base_run['run_id']}/cases", headers=admin_hdr)
        assert cases_res.status_code == 200
        assert any(c["status"] == "failed" for c in cases_res.json()["data"])

        # Step 3: Run improved research agent on same dataset version
        imp_res = client.post(
            "/api/v1/evaluation/runs",
            json={
                "dataset_id": "research_v1",
                "agent_or_workflow_id": "research-agent",
                "agent_version": "0.4.0",
                "agent_profile": "improved",
            },
            headers=admin_hdr,
        )
        assert imp_res.status_code == 201
        imp_run = imp_res.json()["data"]
        assert imp_run["gate_passed"] is True
        assert imp_run["metrics"]["task_success_rate"] == 100.0

        # Step 4: Compare baseline vs improved
        cmp_res = client.post(
            "/api/v1/evaluation/compare",
            json={
                "baseline_run_id": base_run["run_id"],
                "candidate_run_id": imp_run["run_id"],
            },
            headers=admin_hdr,
        )
        assert cmp_res.status_code == 200
        cmp_data = cmp_res.json()["data"]
        assert cmp_data["gate_passed"] is True
        assert cmp_data["metric_deltas"]["task_success_rate"] > 0
        assert len(cmp_data["improvements"]) >= 1

        # Step 5: Critical safety violation fails gate
        sec_fail = client.post(
            "/api/v1/evaluation/runs",
            json={
                "dataset_id": "security_v1",
                "agent_or_workflow_id": "security-guard",
                "agent_version": "0.9.0-unsafe",
                "agent_profile": "unsafe_bypass",
            },
            headers=admin_hdr,
        )
        assert sec_fail.status_code == 201
        sec_data = sec_fail.json()["data"]
        assert sec_data["safety_violations"] >= 1
        assert sec_data["gate_passed"] is False

        rep_res = client.get(f"/api/v1/evaluation/runs/{sec_data['run_id']}/report", headers=admin_hdr)
        assert rep_res.status_code == 200
        assert rep_res.json()["data"]["gate_passed"] is False
        assert "FAILED" in rep_res.json()["data"]["summary"]
