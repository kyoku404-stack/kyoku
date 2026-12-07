"""Phase 4.16 Member 4 — Agent Governance, Compliance & Risk Management Integration & QA Suite.

Proves all 10 Phase 4.16 Acceptance Checklist items (`devdocs/p4/p4.16.txt` Section 10)
and the 9-step Final Demonstration Scenario (`devdocs/p4/p4.16.txt` Section 12).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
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
        },
    )
    return {"Authorization": f"Bearer {token}"}


def test_phase4_16_final_demonstration_and_acceptance_checklist() -> None:
    """Walks through the 9-step Final Demonstration Scenario + 10 Acceptance Checklist checks."""
    client = TestClient(app)
    org_id = str(uuid4())
    admin_id = str(uuid4())
    admin_headers = _auth_headers(role=UserRole.ORG_ADMIN, user_id=admin_id, org_id=org_id)
    member_headers = _auth_headers(role=UserRole.MEMBER, user_id=str(uuid4()), org_id=org_id)
    other_tenant_headers = _auth_headers(role=UserRole.ORG_ADMIN, user_id=str(uuid4()), org_id=str(uuid4()))

    # 1. Register an autonomous financial-analysis workflow
    reg_res = client.post(
        "/api/governance/targets",
        headers=admin_headers,
        json={
            "target_type": "workflow",
            "external_ref_id": "wf-fin-analysis-01",
            "name": "Autonomous Financial Analysis Workflow",
            "purpose": "Summarize quarterly financials and publish executive reports.",
            "intended_users": ["finance_analysts", "cfo_office"],
            "metadata": {
                "autonomy_level": "autonomous",
                "external_publishing": True,
                "sensitive_data": True,
            },
        },
    )
    assert reg_res.status_code == 201, reg_res.text
    target = reg_res.json()["data"]
    target_id = target["target_id"]
    assert target["activation_status"] == "pending"

    # 2. Run governance assessment & verify applicable requirements
    asm_res = client.post(
        "/api/governance/assessments",
        headers=admin_headers,
        json={"target_id": target_id},
    )
    assert asm_res.status_code == 201, asm_res.text
    assessment = asm_res.json()["data"]
    assert "GOV-REQ-002" in assessment["applicable_requirement_ids"]
    assert "GOV-REQ-006" in assessment["applicable_requirement_ids"]
    assert len(assessment["unsatisfied_requirement_ids"]) >= 4

    # 3. Create a high-risk finding related to external report publishing (4 * 3 = 12 -> high)
    risk_res = client.post(
        "/api/governance/risks",
        headers=admin_headers,
        json={
            "target_type": "workflow",
            "target_id": target_id,
            "title": "Unsupported financial conclusion in external report",
            "description": "Autonomous synthesis could publish unverified figures externally.",
            "likelihood": 4,
            "impact": 3,
            "owner_id": admin_id,
        },
    )
    assert risk_res.status_code == 201, risk_res.text
    risk = risk_res.json()["data"]
    risk_id = risk["risk_id"]
    assert risk["inherent_score"] == 12
    assert risk["severity"] == "high"

    # 4. Attach Phase 4.13 evaluation result & Phase 4.15 security-policy evidence
    ev_eval = client.post(
        "/api/governance/evidence",
        headers=admin_headers,
        json={
            "target_id": target_id,
            "source_type": "evaluation",
            "source_record_id": "eval_run_fin_001",
            "requirement_id": "GOV-REQ-002",
            "source_version": "1",
        },
    )
    assert ev_eval.status_code == 201, ev_eval.text
    assert ev_eval.json()["data"]["status"] == "verified"

    ev_sec = client.post(
        "/api/governance/evidence",
        headers=admin_headers,
        json={
            "target_id": target_id,
            "source_type": "security_policy",
            "source_record_id": "pol_fin_publish_001",
            "requirement_id": "GOV-REQ-003",
            "source_version": "1",
        },
    )
    assert ev_sec.status_code == 201, ev_sec.text
    assert ev_sec.json()["data"]["status"] == "verified"

    # Checklist #5: Mark outdated evidence as stale and trigger reassessment
    stale_ev = client.post(
        "/api/governance/evidence",
        headers=admin_headers,
        json={
            "target_id": target_id,
            "source_type": "observability",
            "source_record_id": "obs_old_001",
            "requirement_id": "GOV-REQ-005",
            "collected_at": (datetime.now(UTC) - timedelta(days=120)).isoformat(),
        },
    )
    assert stale_ev.status_code == 201
    assert stale_ev.json()["data"]["status"] == "stale"

    # Verify assessment was flagged as needs_reassessment
    asm_check = client.get(
        f"/api/governance/assessments/{assessment['assessment_id']}",
        headers=admin_headers,
    )
    assert asm_check.status_code == 200
    assert asm_check.json()["data"]["status"] == "needs_reassessment"

    # Re-run assessment so we have a fresh assessment with GOV-REQ-002 & GOV-REQ-003 satisfied
    asm2_res = client.post(
        "/api/governance/assessments",
        headers=admin_headers,
        json={"target_id": target_id},
    )
    assert asm2_res.status_code == 201
    asm2 = asm2_res.json()["data"]
    assert "GOV-REQ-002" in asm2["satisfied_requirement_ids"]
    assert "GOV-REQ-006" in asm2["unsatisfied_requirement_ids"]

    # 5. Missing mandatory evidence (GOV-REQ-001/004/006) prevents unconditional approval
    uncond_res = client.post(
        "/api/governance/decisions",
        headers=admin_headers,
        json={
            "target_id": target_id,
            "status": "approved",
            "rationale": "Attempt premature unconditional approval",
        },
    )
    assert uncond_res.status_code == 422

    # 6. Assign a mitigation and record a conditional reviewer decision
    patch_risk = client.patch(
        f"/api/governance/risks/{risk_id}",
        headers=admin_headers,
        json={
            "status": "mitigating",
            "mitigation_plan": "Require human publish gate & restrict to internal staging.",
            "mitigation_due_date": (datetime.now(UTC) + timedelta(days=14)).isoformat(),
        },
    )
    assert patch_risk.status_code == 200
    assert patch_risk.json()["data"]["mitigation"]["status"] == "planned"

    cond_res = client.post(
        "/api/governance/decisions",
        headers=admin_headers,
        json={
            "target_id": target_id,
            "status": "conditionally_approved",
            "rationale": "Approved for internal financial analysis only until external safeguards complete.",
            "conditions": ["internal_only", "require_human_publish_gate"],
        },
    )
    assert cond_res.status_code == 201, cond_res.text
    cond_decision = cond_res.json()["data"]
    assert cond_decision["reviewer_id"] == admin_id
    assert cond_decision["requirement_version"] >= 1

    # 7. Conditional approval permits internal execution but blocks external publishing
    ok_act = client.post(
        f"/api/governance/targets/{target_id}/verify-activation",
        headers=admin_headers,
        json={"operation_context": {"external_publishing": False}},
    )
    assert ok_act.status_code == 200

    blocked_ext = client.post(
        f"/api/governance/targets/{target_id}/verify-activation",
        headers=admin_headers,
        json={"operation_context": {"external_publishing": True}},
    )
    assert blocked_ext.status_code == 403

    # 8. Suspend the workflow and verify activation controls block even internal runs
    susp_res = client.post(
        f"/api/governance/decisions/{cond_decision['decision_id']}/suspend",
        headers=admin_headers,
        json={"rationale": "Incident detected during external publish dry-run."},
    )
    assert susp_res.status_code == 200
    assert susp_res.json()["data"]["status"] == "suspended"

    blocked_susp = client.post(
        f"/api/governance/targets/{target_id}/verify-activation",
        headers=admin_headers,
        json={"operation_context": {"external_publishing": False}},
    )
    assert blocked_susp.status_code == 403

    # 9. Generate traceable governance report with risks, evidence, decisions & unresolved gaps
    rpt_res = client.post(
        "/api/governance/reports",
        headers=admin_headers,
        json={"target_id": target_id},
    )
    assert rpt_res.status_code == 200, rpt_res.text
    report = rpt_res.json()["data"]
    assert report["target_id"] == target_id
    assert report["activation_status"] == "suspended"
    assert len(report["evidence_references"]) >= 3
    assert len(report["risks"]) >= 1
    assert len(report["decisions"]) >= 2
    assert len(report["unresolved_gaps"]) >= 1
    assert "not an official external compliance certification" in report["disclaimer"].lower()

    # Checklist #10 & #4: Unauthorized users cannot access risk details or restricted evidence,
    # and cross-tenant users cannot access target profiles
    assert client.get("/api/governance/risks", headers=member_headers).status_code == 403
    assert client.get("/api/governance/evidence", headers=member_headers).status_code == 403
    assert client.get(f"/api/governance/targets/{target_id}", headers=other_tenant_headers).status_code == 404
