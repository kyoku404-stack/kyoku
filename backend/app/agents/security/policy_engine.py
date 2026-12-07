"""KEEP Phase 4.15 — Fail-Closed Central Policy Engine."""

from __future__ import annotations

from backend.app.agents.security.context import SecurityContext
from backend.app.agents.security.permissions import (
    REPORT_PUBLISH,
    SECURITY_POLICY_MANAGE,
)
from backend.app.agents.security.policy_models import (
    PolicyDecision,
    PolicyRequest,
    SecurityPolicyRecord,
)
from backend.app.agents.security.policy_registry import PolicyRegistry

_APPROVAL_REQUIRED_ACTIONS = frozenset(
    {
        REPORT_PUBLISH,
        "external_publish",
        "restricted_delete",
        "permission_change",
        "tool.execute:knowledge.update_summary",
        "tool.execute:external_publish",
        "tool.execute:restricted_delete",
    }
)


def _action_matches(pattern: str, action: str) -> bool:
    if pattern == "*" or pattern == action:
        return True
    if pattern.endswith("*"):
        return action.startswith(pattern[:-1])
    return False


def _permission_satisfied(action: str, permissions: frozenset[str]) -> bool:
    if action in permissions:
        return True
    # e.g. "tool.execute:knowledge.search" satisfied by "tool.execute"
    if ":" in action:
        base = action.split(":", 1)[0]
        if base in permissions:
            return True
    return False


class AgentPolicyEngine:
    """Central fail-closed authorization policy engine (RBAC + ABAC + explicit-deny)."""

    def __init__(self, registry: PolicyRegistry | None = None) -> None:
        self.registry = registry or PolicyRegistry()

    def _identity_is_valid(self, context: SecurityContext) -> bool:
        return bool(context.issuer_verified and context.tenant_id and context.principal_id)

    def evaluate(
        self,
        context: SecurityContext,
        request: PolicyRequest,
    ) -> PolicyDecision:
        """Evaluates authorization deterministically; fails closed on any error."""
        try:
            if not self._identity_is_valid(context):
                return PolicyDecision(
                    effect="deny",
                    policy_id=None,
                    reason_code="INVALID_IDENTITY",
                )
            if context.tenant_id != request.tenant_id:
                return PolicyDecision(
                    effect="deny",
                    policy_id=None,
                    reason_code="TENANT_MISMATCH",
                )
            if request.resource_tenant_id and request.resource_tenant_id != context.tenant_id:
                return PolicyDecision(
                    effect="deny",
                    policy_id=None,
                    reason_code="CROSS_TENANT_RESOURCE_DENIED",
                )

            return self._evaluate_policies(context, request)
        except Exception:  # noqa: BLE001 - Fail closed on any policy resolution error
            return PolicyDecision(
                effect="deny",
                policy_id=None,
                reason_code="POLICY_RESOLUTION_ERROR",
            )

    def _evaluate_policies(
        self,
        context: SecurityContext,
        request: PolicyRequest,
    ) -> PolicyDecision:
        policies = [
            p
            for p in self.registry.get_policies(context.tenant_id)
            if p.enabled
            and _action_matches(p.action, request.action)
            and p.resource_type in ("*", request.resource_type)
        ]

        # 1. Explicit deny always overrides any allow
        for pol in policies:
            if pol.effect == "deny" and self._conditions_match(pol, context, request):
                return PolicyDecision(
                    effect="deny",
                    policy_id=pol.policy_id,
                    policy_version=pol.version,
                    reason_code="EXPLICIT_POLICY_DENY",
                )

        # 2. Check agent-level dynamic grant overrides if agent_id is present
        effective_perms = context.permissions
        if context.agent_id:
            agent_grants = self.registry.get_agent_grants(context.tenant_id, context.agent_id)
            if agent_grants is not None:
                effective_perms = effective_perms & agent_grants

        # 3. Check permission grant (deny by default if ungranted)
        if not _permission_satisfied(request.action, effective_perms):
            return PolicyDecision(
                effect="deny",
                policy_id=None,
                reason_code="PERMISSION_NOT_GRANTED",
            )

        # 4. Restricted classification ABAC check
        attrs = request.attributes or {}
        if (
            attrs.get("classification") == "restricted"
            and SECURITY_POLICY_MANAGE not in effective_perms
            and not attrs.get("explicit_resource_grant")
        ):
            return PolicyDecision(
                effect="deny",
                policy_id=None,
                reason_code="RESTRICTED_RESOURCE_DENIED",
            )

        # 5. Policy-driven or built-in approval requirements
        for pol in policies:
            if pol.effect == "require_approval" and self._conditions_match(pol, context, request):
                return PolicyDecision(
                    effect="require_approval",
                    policy_id=pol.policy_id,
                    policy_version=pol.version,
                    reason_code="POLICY_APPROVAL_REQUIRED",
                    obligations=("hitl_approval_required",),
                )

        if request.action in _APPROVAL_REQUIRED_ACTIONS:
            return PolicyDecision(
                effect="require_approval",
                policy_id="builtin-hitl-guard",
                policy_version=1,
                reason_code="SENSITIVE_ACTION_APPROVAL_REQUIRED",
                obligations=("hitl_approval_required",),
            )

        # 6. Explicit allow policy or granted RBAC permission
        for pol in policies:
            if pol.effect == "allow" and self._conditions_match(pol, context, request):
                return PolicyDecision(
                    effect="allow",
                    policy_id=pol.policy_id,
                    policy_version=pol.version,
                    reason_code="POLICY_ALLOWED",
                )

        return PolicyDecision(
            effect="allow",
            policy_id="rbac-default-allow",
            policy_version=1,
            reason_code="RBAC_PERMISSION_GRANTED",
        )

    @staticmethod
    def _conditions_match(
        pol: SecurityPolicyRecord,
        context: SecurityContext,
        request: PolicyRequest,
    ) -> bool:
        if not pol.conditions:
            return True
        req_agent = pol.conditions.get("agent_id")
        if req_agent and req_agent != context.agent_id:
            return False
        req_res_id = pol.conditions.get("resource_id")
        return not (req_res_id and req_res_id != request.resource_id)
