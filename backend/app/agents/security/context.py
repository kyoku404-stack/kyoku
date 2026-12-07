"""KEEP Phase 4.15 — Trusted Agent Security Context & Scoped Propagation."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from backend.app.agents.errors import AgentSecurityIdentityError
from backend.app.agents.security.identities import PrincipalType
from backend.app.agents.security.roles import resolve_permissions_for_roles


@dataclass(frozen=True)
class SecurityContext:
    """Immutable, server-verified security context for KEEP agent executions.

    Never construct from client payloads or LLM outputs with `issuer_verified=True`.
    """

    tenant_id: str
    principal_id: str
    principal_type: PrincipalType
    execution_id: str | None
    agent_id: str | None
    permissions: frozenset[str]
    correlation_id: str
    roles: tuple[str, ...] = ()
    issuer_verified: bool = True

    def __post_init__(self) -> None:
        if not self.tenant_id or not self.principal_id:
            raise AgentSecurityIdentityError("SecurityContext requires non-empty tenant_id and principal_id.")


def build_verified_context(
    *,
    tenant_id: str,
    principal_id: str,
    principal_type: PrincipalType = "user",
    roles: list[str] | tuple[str, ...] = (),
    explicit_permissions: frozenset[str] | set[str] | None = None,
    execution_id: str | None = None,
    agent_id: str | None = None,
    correlation_id: str | None = None,
) -> SecurityContext:
    """Constructs a server-verified SecurityContext from trusted KEEP identity records."""
    role_perms = resolve_permissions_for_roles(list(roles))
    merged = frozenset(role_perms | (set(explicit_permissions) if explicit_permissions else set()))
    return SecurityContext(
        tenant_id=tenant_id,
        principal_id=principal_id,
        principal_type=principal_type,
        execution_id=execution_id,
        agent_id=agent_id,
        permissions=merged,
        correlation_id=correlation_id or f"corr_{uuid.uuid4().hex[:12]}",
        roles=tuple(roles),
        issuer_verified=True,
    )


def delegate_scoped_context(
    parent: SecurityContext,
    *,
    agent_id: str,
    requested_permissions: frozenset[str] | set[str],
    execution_id: str | None = None,
) -> SecurityContext:
    """Creates a child agent context that can only narrow—never escalate—parent permissions."""
    if not parent.issuer_verified:
        raise AgentSecurityIdentityError("Cannot delegate from an unverified SecurityContext.")
    narrowed = parent.permissions & frozenset(requested_permissions)
    return SecurityContext(
        tenant_id=parent.tenant_id,
        principal_id=parent.principal_id,
        principal_type="agent",
        execution_id=execution_id or parent.execution_id,
        agent_id=agent_id,
        permissions=narrowed,
        correlation_id=parent.correlation_id,
        roles=parent.roles,
        issuer_verified=True,
    )


def serialize_context_for_worker(ctx: SecurityContext) -> dict[str, object]:
    """Serializes verified context metadata for worker handoff."""
    if not ctx.issuer_verified:
        raise AgentSecurityIdentityError("Refusing to propagate unverified SecurityContext.")
    return {
        "tenant_id": ctx.tenant_id,
        "principal_id": ctx.principal_id,
        "principal_type": ctx.principal_type,
        "execution_id": ctx.execution_id,
        "agent_id": ctx.agent_id,
        "roles": list(ctx.roles),
        "permissions": sorted(ctx.permissions),
        "correlation_id": ctx.correlation_id,
        "issuer_verified": True,
    }


def verify_worker_context(
    payload: dict[str, object],
    *,
    expected_tenant_id: str | None = None,
) -> SecurityContext:
    """Validates a propagated worker security payload and rejects spoofed or unverified contexts."""
    if payload.get("issuer_verified") is not True:
        raise AgentSecurityIdentityError("Queued message lacks server-verified security context.")
    tenant_id = str(payload.get("tenant_id") or "").strip()
    principal_id = str(payload.get("principal_id") or "").strip()
    if not tenant_id or not principal_id:
        raise AgentSecurityIdentityError("Propagated security context missing tenant_id or principal_id.")
    if expected_tenant_id and tenant_id != expected_tenant_id:
        raise AgentSecurityIdentityError(
            f"Spoofed or mismatched tenant_id '{tenant_id}' (expected '{expected_tenant_id}')."
        )
    raw_roles = tuple(str(r) for r in (payload.get("roles") or []))  # type: ignore[union-attr]
    raw_perms = frozenset(str(p) for p in (payload.get("permissions") or []))  # type: ignore[union-attr]
    # Re-intersect against trusted server-side role permissions so a tampered queue payload cannot escalate!
    trusted_role_perms = resolve_permissions_for_roles(raw_roles)
    safe_perms = raw_perms & trusted_role_perms if trusted_role_perms else frozenset()
    return SecurityContext(
        tenant_id=tenant_id,
        principal_id=principal_id,
        principal_type=str(payload.get("principal_type") or "agent"),  # type: ignore[arg-type]
        execution_id=str(payload["execution_id"]) if payload.get("execution_id") else None,
        agent_id=str(payload["agent_id"]) if payload.get("agent_id") else None,
        permissions=safe_perms,
        correlation_id=str(payload.get("correlation_id") or f"corr_{uuid.uuid4().hex[:12]}"),
        roles=raw_roles,
        issuer_verified=True,
    )
