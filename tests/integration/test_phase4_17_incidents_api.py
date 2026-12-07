"""Phase 4.17 Member 4 — Agent Incident Management & Recovery Integration & QA Suite.

Proves all 10 Phase 4.17 Acceptance Checklist items (`devdocs/p4/p4.17.txt` Section 11)
and both Final Demonstration Scenarios (`devdocs/p4/p4.17.txt` Section 13).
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


def test_phase4_17_final_demonstration_and_acceptance_checklist() -> None:
    """Walks through both Final Demonstration Scenarios and all 10 Acceptance Checklist items."""
    client = TestClient(app)
    org_id = str(uuid4())
    admin_id = str(uuid4())
    admin_headers = _auth_headers(role=UserRole.ORG_ADMIN, user_id=admin_id, org_id=org_id)
    member_headers = _auth_headers(role=UserRole.MEMBER, user_id=str(uuid4()), org_id=org_id)
    other_tenant_headers = _auth_headers(role=UserRole.ORG_ADMIN, user_id=str(uuid4()), org_id=str(uuid4()))

    # 1. Create incident from authenticated observability connector alert
    sig1 = client.post(
        "/api/incidents/signals",
        headers=admin_headers,
        json={
            "source": "observability",
            "signal_type": "connector_error_rate_high",
            "resource_type": "connector",
            "resource_id": "conn-rag-research-01",
            "correlation_id": "corr-research-001",
            "details": {"error_rate": 0.95},
        },
    )
    assert sig1.status_code == 201, sig1.text
    assert sig1.json()["data"]["deduplicated"] is False
    inc1 = sig1.json()["data"]["incident"]
    inc1_id = inc1["incident_id"]
    assert inc1["severity"] == "high"
    assert inc1["status"] == "open"

    # 2. Deduplicate repeated signal without merging unrelated incidents
    sig_dup = client.post(
        "/api/incidents/signals",
        headers=admin_headers,
        json={
            "source": "observability",
            "signal_type": "connector_error_rate_high",
            "resource_type": "connector",
            "resource_id": "conn-rag-research-01",
            "correlation_id": "corr-research-001",
        },
    )
    assert sig_dup.status_code == 201
    assert sig_dup.json()["data"]["deduplicated"] is True
    assert sig_dup.json()["data"]["incident"]["incident_id"] == inc1_id
    assert sig_dup.json()["data"]["incident"]["signal_count"] == 2

    sig_other = client.post(
        "/api/incidents/signals",
        headers=admin_headers,
        json={
            "source": "security",
            "signal_type": "cross_tenant_access_attempt",
            "resource_type": "workflow",
            "resource_id": "wf-other-01",
            "details": {"cross_tenant_suspected": True},
        },
    )
    assert sig_other.status_code == 201
    assert sig_other.json()["data"]["deduplicated"] is False
    inc2_id = sig_other.json()["data"]["incident"]["incident_id"]
    assert inc2_id != inc1_id
    assert sig_other.json()["data"]["incident"]["severity"] == "critical"

    # 3. Tenant isolation for incident records and timelines
    assert client.get(f"/api/incidents/{inc1_id}", headers=other_tenant_headers).status_code == 404
    assert client.get(f"/api/incidents/{inc1_id}/timeline", headers=other_tenant_headers).status_code == 404

    # 4. Reject unauthorized containment and recovery requests
    unauth_contain = client.post(
        f"/api/incidents/{inc1_id}/contain",
        headers=member_headers,
        json={
            "action_type": "pause_workflow",
            "target_type": "workflow",
            "target_id": "wf-research-01",
        },
    )
    assert unauth_contain.status_code == 403

    # 5. Failed cancellation is NOT reported as successful containment
    failed_cancel = client.post(
        f"/api/incidents/{inc1_id}/contain",
        headers=admin_headers,
        json={
            "action_type": "cancel_execution",
            "target_type": "execution",
            "target_id": "exec-stuck-01",
            "parameters": {"simulate_failure": True},
        },
    )
    assert failed_cancel.status_code == 200
    assert failed_cancel.json()["data"]["action"]["status"] == "failed"
    assert failed_cancel.json()["data"]["incident"]["status"] == "open"

    # Apply valid containment (pause affected workflow)
    assign_res = client.post(
        f"/api/incidents/{inc1_id}/assign",
        headers=admin_headers,
        json={"owner_id": admin_id},
    )
    assert assign_res.status_code == 200

    contain_ok = client.post(
        f"/api/incidents/{inc1_id}/contain",
        headers=admin_headers,
        json={
            "action_type": "pause_workflow",
            "target_type": "workflow",
            "target_id": "wf-research-01",
            "idempotency_key": "idem-pause-01",
        },
    )
    assert contain_ok.status_code == 200
    assert contain_ok.json()["data"]["incident"]["status"] == "contained"

    # Controlled connector health check
    hc_res = client.post(
        f"/api/incidents/{inc1_id}/recover",
        headers=admin_headers,
        json={
            "action_type": "health_check_connector",
            "target_type": "connector",
            "target_id": "conn-rag-research-01",
            "idempotency_key": "idem-hc-01",
        },
    )
    assert hc_res.status_code == 200
    assert hc_res.json()["data"]["incident"]["status"] == "recovering"

    # 6. Retries cannot duplicate completed external side effects
    dup_side_effect = client.post(
        f"/api/incidents/{inc1_id}/recover",
        headers=admin_headers,
        json={
            "action_type": "retry_execution",
            "target_type": "execution",
            "target_id": "exec-publish-01",
            "parameters": {
                "side_effect_key": "publish_report_01",
                "completed_side_effects": ["publish_report_01"],
            },
        },
    )
    assert dup_side_effect.status_code == 409

    # 7. High-impact recovery requires Phase 4.12 human approval
    needs_approval = client.post(
        f"/api/incidents/{inc1_id}/recover",
        headers=admin_headers,
        json={
            "action_type": "resume_workflow",
            "target_type": "workflow",
            "target_id": "wf-research-01",
            "high_impact": True,
        },
    )
    assert needs_approval.status_code == 403

    # 8. Approved resume succeeds and records revalidated principal/tenant
    resume_ok = client.post(
        f"/api/incidents/{inc1_id}/recover",
        headers=admin_headers,
        json={
            "action_type": "resume_workflow",
            "target_type": "workflow",
            "target_id": "wf-research-01",
            "high_impact": True,
            "approval_id": "appr_verified_001",
            "idempotency_key": "idem-resume-01",
        },
    )
    assert resume_ok.status_code == 200
    assert resume_ok.json()["data"]["action"]["status"] == "succeeded"

    # 9. Incident closure requires passing recovery verification (cannot close directly from recovering)
    close_unverified = client.post(
        f"/api/incidents/{inc1_id}/close",
        headers=admin_headers,
        json={
            "root_cause": "Stale connector token",
            "impact_summary": "Research workflow paused",
            "corrective_actions": ["Rotate connector token"],
        },
    )
    assert close_unverified.status_code == 422

    # Record passing verification -> resolved
    resolve_res = client.post(
        f"/api/incidents/{inc1_id}/resolve",
        headers=admin_headers,
        json={
            "evidence_summary": "Connector health probe passed and workflow resumed cleanly.",
            "checks": {"connector_healthy": True, "zero_errors_15m": True},
            "passed": True,
        },
    )
    assert resolve_res.status_code == 200
    assert resolve_res.json()["data"]["incident"]["status"] == "resolved"

    # 10. Close incident with postmortem report & inspect timeline/actions
    close_ok = client.post(
        f"/api/incidents/{inc1_id}/close",
        headers=admin_headers,
        json={
            "root_cause": "Retrieval connector returned 503 after expired credentials.",
            "impact_summary": "Autonomous research paused for 12 minutes.",
            "corrective_actions": ["Automate token refresh", "Add pre-flight health probe"],
            "lessons_learned": "Gate external connectors with proactive health checks.",
        },
    )
    assert close_ok.status_code == 200
    assert close_ok.json()["data"]["incident"]["status"] == "closed"
    assert "corrective_actions" in close_ok.json()["data"]["postmortem"]

    actions_res = client.get(f"/api/incidents/{inc1_id}/actions", headers=admin_headers)
    assert actions_res.status_code == 200
    assert len(actions_res.json()["data"]) >= 4

    timeline_res = client.get(f"/api/incidents/{inc1_id}/timeline", headers=admin_headers)
    assert timeline_res.status_code == 200
    assert len(timeline_res.json()["data"]) >= 6
