"""KEEP Phase 4.15 Member 2 Unit Tests — Central Policy Engine (Allow, Deny, Approval & Fail-Closed)."""

from __future__ import annotations

from backend.app.agents.security.context import SecurityContext, build_verified_context
from backend.app.agents.security.permissions import (
    KNOWLEDGE_READ,
    REPORT_PUBLISH,
    SECURITY_POLICY_MANAGE,
)
from backend.app.agents.security.policy_engine import AgentPolicyEngine
from backend.app.agents.security.policy_models import PolicyRequest, SecurityPolicyRecord
from backend.app.agents.security.policy_registry import PolicyRegistry


def test_policy_engine_allow_deny_approval_and_fail_closed() -> None:
    registry = PolicyRegistry()
    engine = AgentPolicyEngine(registry)

    member_ctx = build_verified_context(
        tenant_id="tenant-a",
        principal_id="user-1",
        roles=["project_manager"],
        execution_id="exec-1",
        agent_id="research-agent",
    )

    # 1. Authorized read in same tenant -> allow
    d_allow = engine.evaluate(
        member_ctx,
        PolicyRequest(
            principal_id="user-1",
            tenant_id="tenant-a",
            action=KNOWLEDGE_READ,
            resource_type="document",
            resource_id="doc-1",
            execution_id="exec-1",
            resource_tenant_id="tenant-a",
        ),
    )
    assert d_allow.effect == "allow"

    # 2. Cross-tenant resource access -> deny
    d_cross = engine.evaluate(
        member_ctx,
        PolicyRequest(
            principal_id="user-1",
            tenant_id="tenant-a",
            action=KNOWLEDGE_READ,
            resource_type="document",
            resource_id="doc-secret-b",
            execution_id="exec-1",
            resource_tenant_id="tenant-b",
        ),
    )
    assert d_cross.effect == "deny"
    assert d_cross.reason_code == "CROSS_TENANT_RESOURCE_DENIED"

    # 3. Ungranted admin action -> deny by default
    d_ungranted = engine.evaluate(
        member_ctx,
        PolicyRequest(
            principal_id="user-1",
            tenant_id="tenant-a",
            action=SECURITY_POLICY_MANAGE,
            resource_type="policy",
            resource_id=None,
            execution_id="exec-1",
        ),
    )
    assert d_ungranted.effect == "deny"
    assert d_ungranted.reason_code == "PERMISSION_NOT_GRANTED"

    # 4. External publish -> require_approval
    d_apr = engine.evaluate(
        member_ctx,
        PolicyRequest(
            principal_id="user-1",
            tenant_id="tenant-a",
            action=REPORT_PUBLISH,
            resource_type="report",
            resource_id="rep-1",
            execution_id="exec-1",
        ),
    )
    assert d_apr.effect == "require_approval"

    # 5. Explicit deny policy overrides allow
    registry.set_policies(
        "tenant-a",
        [
            SecurityPolicyRecord(
                policy_id="pol_deny_doc1",
                tenant_id="tenant-a",
                version=1,
                effect="deny",
                action=KNOWLEDGE_READ,
                resource_type="document",
                conditions={"resource_id": "doc-1"},
                enabled=True,
                updated_by="admin",
            )
        ],
    )
    d_override = engine.evaluate(
        member_ctx,
        PolicyRequest(
            principal_id="user-1",
            tenant_id="tenant-a",
            action=KNOWLEDGE_READ,
            resource_type="document",
            resource_id="doc-1",
            execution_id="exec-1",
        ),
    )
    assert d_override.effect == "deny"
    assert d_override.reason_code == "EXPLICIT_POLICY_DENY"

    # 6. Unverified context fails closed
    unverified = SecurityContext(
        tenant_id="tenant-a",
        principal_id="spoof",
        principal_type="user",
        execution_id="exec-x",
        agent_id=None,
        permissions=frozenset({KNOWLEDGE_READ}),
        correlation_id="corr-x",
        issuer_verified=False,
    )
    d_fail_closed = engine.evaluate(
        unverified,
        PolicyRequest(
            principal_id="spoof",
            tenant_id="tenant-a",
            action=KNOWLEDGE_READ,
            resource_type="document",
            resource_id="doc-1",
            execution_id="exec-x",
        ),
    )
    assert d_fail_closed.effect == "deny"
    assert d_fail_closed.reason_code == "INVALID_IDENTITY"
