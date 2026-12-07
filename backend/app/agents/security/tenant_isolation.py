"""KEEP Phase 4.15 — Server-Side Tenant Isolation Guard."""

from __future__ import annotations

from backend.app.agents.errors import AgentSecurityTenantMismatchError
from backend.app.agents.security.context import SecurityContext


def enforce_tenant_scope(context: SecurityContext, target_tenant_id: str) -> None:
    """Strictly enforces that `target_tenant_id` matches the verified `context.tenant_id`."""
    if not target_tenant_id or context.tenant_id != target_tenant_id:
        raise AgentSecurityTenantMismatchError(
            f"Tenant '{context.tenant_id}' cannot access resource in tenant '{target_tenant_id}'."
        )
