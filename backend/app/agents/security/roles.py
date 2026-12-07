"""KEEP Phase 4.15 — Least-Privilege Agent & Service Role Definitions."""

from __future__ import annotations

from backend.app.agents.security.permissions import (
    ALL_AGENT_PERMISSIONS,
    INSIGHT_CREATE_CANDIDATE,
    INTELLIGENCE_SCAN,
    KNOWLEDGE_READ,
    KNOWLEDGE_SEARCH,
    MEMORY_READ,
    MEMORY_WRITE,
    REPORT_CREATE_DRAFT,
    REPORT_PUBLISH,
    RESEARCH_EXECUTE,
    RESEARCH_FINDINGS_READ,
    SECURITY_AUDIT_READ,
    SECURITY_POLICY_MANAGE,
    TOOL_EXECUTE,
    WORKFLOW_CANCEL,
    WORKFLOW_EXECUTE,
)

DEFAULT_AGENT_ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "research_agent": frozenset(
        {
            KNOWLEDGE_READ,
            KNOWLEDGE_SEARCH,
            RESEARCH_EXECUTE,
            MEMORY_READ,
            TOOL_EXECUTE,
        }
    ),
    "synthesis_agent": frozenset(
        {
            RESEARCH_FINDINGS_READ,
            REPORT_CREATE_DRAFT,
            MEMORY_READ,
        }
    ),
    "intelligence_agent": frozenset(
        {
            INTELLIGENCE_SCAN,
            INSIGHT_CREATE_CANDIDATE,
            KNOWLEDGE_READ,
        }
    ),
    "workflow_service": frozenset(
        {
            WORKFLOW_EXECUTE,
            WORKFLOW_CANCEL,
            TOOL_EXECUTE,
            MEMORY_READ,
            MEMORY_WRITE,
        }
    ),
    "security_admin": frozenset(
        {
            SECURITY_POLICY_MANAGE,
            SECURITY_AUDIT_READ,
        }
    ),
    # KEEP user role mappings (least privilege; never grants wildcard)
    "viewer": frozenset({KNOWLEDGE_READ, KNOWLEDGE_SEARCH}),
    "member": frozenset(
        {
            KNOWLEDGE_READ,
            KNOWLEDGE_SEARCH,
            RESEARCH_EXECUTE,
            RESEARCH_FINDINGS_READ,
            MEMORY_READ,
            REPORT_CREATE_DRAFT,
            TOOL_EXECUTE,
            WORKFLOW_EXECUTE,
        }
    ),
    "project_manager": frozenset(
        {
            KNOWLEDGE_READ,
            KNOWLEDGE_SEARCH,
            RESEARCH_EXECUTE,
            RESEARCH_FINDINGS_READ,
            MEMORY_READ,
            MEMORY_WRITE,
            REPORT_CREATE_DRAFT,
            REPORT_PUBLISH,
            TOOL_EXECUTE,
            INTELLIGENCE_SCAN,
            WORKFLOW_EXECUTE,
            WORKFLOW_CANCEL,
        }
    ),
    "org_admin": ALL_AGENT_PERMISSIONS,
    "orgadmin": ALL_AGENT_PERMISSIONS,
    "admin": ALL_AGENT_PERMISSIONS,
    "super_admin": ALL_AGENT_PERMISSIONS,
}


def resolve_permissions_for_roles(roles: list[str] | tuple[str, ...]) -> frozenset[str]:
    """Resolves explicit permissions for trusted server-side roles (deny by default)."""
    perms: set[str] = set()
    for role in roles:
        key = role.strip().lower()
        perms.update(DEFAULT_AGENT_ROLE_PERMISSIONS.get(key, frozenset()))
    return frozenset(perms)
