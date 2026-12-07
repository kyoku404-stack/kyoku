"""Phase 4.14 Member 4 — Agent Monitoring & Observability Integration & QA Suite.

Proves all 16 Phase 4.14 Definition-of-Done checklist items (`devdocs/p4/p4.14.txt` Section 14)
and the 8-step Final Demonstration Scenario:
1. Start a KEEP research execution and capture parent/child trace spans.
2. Introduce a controlled failure/delay; observe in logs, metrics, and triggered alert.
3. Inspect execution, events, trace, and alerts via `/api/v1/observability/*`.
4. Rerun cleanly and verify improvement + sensitive data redaction + tenant isolation.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.agents.observability.diagnostics import ExecutionDiagnosticsService
from backend.app.agents.observability.repository import SqlAlchemyObservabilityRepository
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
        "X-Request-ID": f"corr-p414-{uuid4().hex[:8]}",
    }


class TestPhase414ObservabilityIntegration:
    @pytest.mark.asyncio
    async def test_01_demo_trace_failure_alert_redaction_and_tenant_isolation(
        self,
        client: TestClient,
    ) -> None:
        org_a = str(uuid4())
        org_b = str(uuid4())
        hdr_a = _auth_headers(UserRole.ORG_ADMIN, org_id=org_a)
        hdr_b = _auth_headers(UserRole.ORG_ADMIN, org_id=org_b)

        # Unauthenticated rejected
        assert client.get("/api/v1/observability/overview").status_code == 401

        svc = ExecutionDiagnosticsService(
            repository=SqlAlchemyObservabilityRepository(async_session_factory)
        )
        app.state.observability_diagnostics_service = svc

        # Step 1-3: Trace a failing research workflow with secret redaction
        exec_fail_id = f"exec-fail-{uuid4().hex[:8]}"
        with svc.tracer.start_span(
            "research.workflow",
            tenant_id=org_a,
            execution_id=exec_fail_id,
            attributes={"authorization": "Bearer top-secret-token"},
        ) as root:
            with svc.tracer.start_span("knowledge.search", component="retrieval"):
                pass
            with svc.tracer.start_span("evidence.validation", component="validator") as val_span:
                val_span.record_error("CitationValidationError", "Missing source citation")
            fail_trace_id = root.span.trace_id

        await svc.record_execution_summary(
            tenant_id=org_a,
            execution_id=exec_fail_id,
            workflow_id="research-workflow",
            agent_id="research-agent",
            trace_id=fail_trace_id,
            outcome="failed",
            duration_ms=6200,
            retries=2,
            token_usage=410,
            error_code="CITATION_VALIDATION_FAILED",
        )

        # Step 4-6: Inspect execution, events, trace, alerts, and overview via Operations API
        diag_res = client.get(f"/api/v1/observability/executions/{exec_fail_id}", headers=hdr_a)
        assert diag_res.status_code == 200, diag_res.text
        assert diag_res.json()["data"]["trace_id"] == fail_trace_id
        assert diag_res.json()["data"]["outcome"] == "failed"

        ev_res = client.get(f"/api/v1/observability/executions/{exec_fail_id}/events", headers=hdr_a)
        assert ev_res.status_code == 200
        assert len(ev_res.json()["data"]) >= 1

        trace_res = client.get(f"/api/v1/observability/traces/{fail_trace_id}", headers=hdr_a)
        assert trace_res.status_code == 200
        trace_data = trace_res.json()["data"]
        assert len(trace_data["spans"]) == 3
        assert trace_data["spans"][0]["attributes"]["authorization"] == "***REDACTED***"

        alerts_res = client.get("/api/v1/observability/alerts", headers=hdr_a)
        assert alerts_res.status_code == 200
        rule_ids = {a["rule_id"] for a in alerts_res.json()["data"]}
        assert "workflow_failure_spike" in rule_ids
        assert "high_latency" in rule_ids

        # Step 7: Fix cause and rerun cleanly
        exec_ok_id = f"exec-ok-{uuid4().hex[:8]}"
        with svc.tracer.start_span(
            "research.workflow",
            tenant_id=org_a,
            execution_id=exec_ok_id,
        ) as ok_root:
            ok_trace_id = ok_root.span.trace_id

        await svc.record_execution_summary(
            tenant_id=org_a,
            execution_id=exec_ok_id,
            workflow_id="research-workflow",
            agent_id="research-agent",
            trace_id=ok_trace_id,
            outcome="succeeded",
            duration_ms=420,
            retries=0,
            token_usage=230,
        )

        ov_res = client.get("/api/v1/observability/overview", headers=hdr_a)
        assert ov_res.status_code == 200
        assert ov_res.json()["data"]["total_executions"] == 2
        assert ov_res.json()["data"]["succeeded_executions"] == 1

        agent_res = client.get("/api/v1/observability/agents/research-agent/metrics", headers=hdr_a)
        assert agent_res.status_code == 200
        assert agent_res.json()["data"]["total_executions"] == 2

        health_res = client.get("/api/v1/observability/health", headers=hdr_a)
        assert health_res.status_code == 200
        assert health_res.json()["data"]["application_status"] == "healthy"

        # Step 8: Cross-tenant isolation on executions, events, traces, and alerts
        assert client.get(f"/api/v1/observability/executions/{exec_fail_id}", headers=hdr_b).status_code == 404
        assert client.get(f"/api/v1/observability/traces/{fail_trace_id}", headers=hdr_b).status_code == 404
        assert client.get("/api/v1/observability/alerts", headers=hdr_b).json()["data"] == []
