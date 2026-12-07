"""KEEP Phase 4.15 — Agent Security, Permissions & Governance Package."""

from backend.app.agents.security.approval_guard import ApprovalRevalidationGuard
from backend.app.agents.security.audit import SecurityAuditService
from backend.app.agents.security.context import (
    SecurityContext,
    build_verified_context,
    delegate_scoped_context,
    serialize_context_for_worker,
    verify_worker_context,
)
from backend.app.agents.security.enforcement import (
    PolicyEnforcementPoint,
    execute_authorized_tool,
)
from backend.app.agents.security.identities import (
    PrincipalAssignmentRecord,
    PrincipalStatus,
    PrincipalType,
    RoleRecord,
    SecurityPrincipalRecord,
)
from backend.app.agents.security.permissions import ALL_AGENT_PERMISSIONS
from backend.app.agents.security.policy_engine import AgentPolicyEngine
from backend.app.agents.security.policy_models import (
    AgentPermissionGrantUpdate,
    PolicyDecision,
    PolicyRequest,
    PolicySimulationRequest,
    SecurityAlertRecord,
    SecurityAuditEventRecord,
    SecurityPolicyCreate,
    SecurityPolicyRecord,
    SecurityPolicyUpdate,
)
from backend.app.agents.security.policy_registry import PolicyRegistry
from backend.app.agents.security.redaction import redact_security_details
from backend.app.agents.security.repository import (
    BaseAgentSecurityRepository,
    InMemoryAgentSecurityRepository,
    SqlAlchemyAgentSecurityRepository,
)
from backend.app.agents.security.resource_access import ResourceAccessGuard
from backend.app.agents.security.roles import (
    DEFAULT_AGENT_ROLE_PERMISSIONS,
    resolve_permissions_for_roles,
)
from backend.app.agents.security.tenant_isolation import enforce_tenant_scope
from backend.app.agents.security.threat_detection import DeterministicThreatDetector

__all__ = [
    "ALL_AGENT_PERMISSIONS",
    "DEFAULT_AGENT_ROLE_PERMISSIONS",
    "AgentPermissionGrantUpdate",
    "AgentPolicyEngine",
    "ApprovalRevalidationGuard",
    "BaseAgentSecurityRepository",
    "DeterministicThreatDetector",
    "InMemoryAgentSecurityRepository",
    "PolicyDecision",
    "PolicyEnforcementPoint",
    "PolicyRegistry",
    "PolicyRequest",
    "PolicySimulationRequest",
    "PrincipalAssignmentRecord",
    "PrincipalStatus",
    "PrincipalType",
    "ResourceAccessGuard",
    "RoleRecord",
    "SecurityAlertRecord",
    "SecurityAuditEventRecord",
    "SecurityAuditService",
    "SecurityContext",
    "SecurityPolicyCreate",
    "SecurityPolicyRecord",
    "SecurityPolicyUpdate",
    "SecurityPrincipalRecord",
    "SqlAlchemyAgentSecurityRepository",
    "build_verified_context",
    "delegate_scoped_context",
    "enforce_tenant_scope",
    "execute_authorized_tool",
    "redact_security_details",
    "resolve_permissions_for_roles",
    "serialize_context_for_worker",
    "verify_worker_context",
]
