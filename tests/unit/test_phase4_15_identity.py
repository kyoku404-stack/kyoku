"""KEEP Phase 4.15 Member 1 Unit Tests — Agent Identity, Delegation & Worker Propagation."""

from __future__ import annotations

import pytest

from backend.app.agents.errors import AgentSecurityIdentityError
from backend.app.agents.security.context import (
    build_verified_context,
    delegate_scoped_context,
    serialize_context_for_worker,
    verify_worker_context,
)
from backend.app.agents.security.permissions import (
    KNOWLEDGE_READ,
    SECURITY_POLICY_MANAGE,
)


def test_scoped_delegation_narrows_and_never_escalates() -> None:
    parent = build_verified_context(
        tenant_id="tenant-a",
        principal_id="user-1",
        roles=["member"],
        execution_id="exec-1",
    )
    assert KNOWLEDGE_READ in parent.permissions
    assert SECURITY_POLICY_MANAGE not in parent.permissions

    # Delegating to an agent requesting admin permission cannot escalate beyond parent
    child = delegate_scoped_context(
        parent,
        agent_id="research-agent",
        requested_permissions={KNOWLEDGE_READ, SECURITY_POLICY_MANAGE},
    )
    assert KNOWLEDGE_READ in child.permissions
    assert SECURITY_POLICY_MANAGE not in child.permissions
    assert child.principal_type == "agent"


def test_worker_propagation_rejects_unverified_and_spoofed_contexts() -> None:
    ctx = build_verified_context(
        tenant_id="tenant-a",
        principal_id="user-1",
        roles=["viewer"],
        execution_id="exec-2",
        agent_id="research-agent",
    )
    carrier = serialize_context_for_worker(ctx)
    restored = verify_worker_context(carrier, expected_tenant_id="tenant-a")
    assert restored.tenant_id == "tenant-a"
    assert restored.permissions == ctx.permissions

    # Spoofed permission injected into queued payload is stripped against server role
    tampered = dict(carrier)
    tampered["permissions"] = [KNOWLEDGE_READ, SECURITY_POLICY_MANAGE]
    verified_tampered = verify_worker_context(tampered, expected_tenant_id="tenant-a")
    assert SECURITY_POLICY_MANAGE not in verified_tampered.permissions

    # Unverified or cross-tenant payload raises AgentSecurityIdentityError
    with pytest.raises(AgentSecurityIdentityError):
        verify_worker_context({"tenant_id": "tenant-a", "principal_id": "u1", "issuer_verified": False})

    with pytest.raises(AgentSecurityIdentityError):
        verify_worker_context(carrier, expected_tenant_id="tenant-b")
