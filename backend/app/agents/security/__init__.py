"""KEEP Phase 4.15 — Agent Security, Permissions & Governance Package."""

from backend.app.agents.security.context import (
    SecurityContext,
    build_verified_context,
    delegate_scoped_context,
    serialize_context_for_worker,
    verify_worker_context,
)
from backend.app.agents.security.identities import (
    PrincipalAssignmentRecord,
    PrincipalStatus,
    PrincipalType,
    RoleRecord,
    SecurityPrincipalRecord,
)
from backend.app.agents.security.permissions import ALL_AGENT_PERMISSIONS
from backend.app.agents.security.roles import (
    DEFAULT_AGENT_ROLE_PERMISSIONS,
    resolve_permissions_for_roles,
)

__all__ = [
    "ALL_AGENT_PERMISSIONS",
    "DEFAULT_AGENT_ROLE_PERMISSIONS",
    "PrincipalAssignmentRecord",
    "PrincipalStatus",
    "PrincipalType",
    "RoleRecord",
    "SecurityContext",
    "SecurityPrincipalRecord",
    "build_verified_context",
    "delegate_scoped_context",
    "resolve_permissions_for_roles",
    "serialize_context_for_worker",
    "verify_worker_context",
]
