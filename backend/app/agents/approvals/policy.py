"""KEEP Phase 4.12 — Deterministic Approval Policy Engine & Security Rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from backend.app.agents.approvals.contracts import (
    ApprovalRequestRecord,
    ApprovalSecurityContext,
    utc_now,
)
from backend.app.agents.errors import (
    ApprovalAccessDeniedError,
    ApprovalExpiredError,
    ApprovalPolicyInvalidatedError,
    ApprovalQuorumInvalidError,
    ApprovalSelfApprovalError,
    ApprovalTenantViolationError,
)


@dataclass(frozen=True)
class ApprovalPolicy:
    """Deterministic policy governing approval requirements and approver constraints."""

    policy_version: str = "v1"
    require_approval: bool = True
    required_approvals: int = 1
    allow_self_approval: bool = False
    require_distinct_approvers: bool = True
    max_approval_age_seconds: int = 1800
    allowed_approver_roles: frozenset[str] = field(
        default_factory=lambda: frozenset({"org_admin", "orgadmin", "admin", "project_manager"})
    )


DEFAULT_ACTION_POLICIES: dict[str, ApprovalPolicy] = {
    "knowledge.search": ApprovalPolicy(
        policy_version="v1",
        require_approval=False,
        required_approvals=1,
        allow_self_approval=False,
    ),
    "report.create_draft": ApprovalPolicy(
        policy_version="v1",
        require_approval=False,
        required_approvals=1,
        allow_self_approval=False,
    ),
    "knowledge.update_summary": ApprovalPolicy(
        policy_version="v1",
        require_approval=True,
        required_approvals=1,
        allow_self_approval=False,
    ),
    "external_publish": ApprovalPolicy(
        policy_version="v1",
        require_approval=True,
        required_approvals=1,
        allow_self_approval=False,
    ),
    "restricted_delete": ApprovalPolicy(
        policy_version="v1",
        require_approval=True,
        required_approvals=2,
        allow_self_approval=False,
    ),
    "permission_change": ApprovalPolicy(
        policy_version="v1",
        require_approval=True,
        required_approvals=2,
        allow_self_approval=False,
        allowed_approver_roles=frozenset({"org_admin", "orgadmin", "admin", "super_admin"}),
    ),
}

HIGH_RISK_ACTION_TYPES = frozenset(
    {
        "external_publish",
        "restricted_delete",
        "permission_change",
        "knowledge.update_summary",
    }
)


def evaluate_approval_policy(
    action_type: str,
    risk_level: str,
    actor_roles: set[str],
    policy: ApprovalPolicy,
) -> bool:
    """Deterministically evaluates whether an action requires human approval."""
    if risk_level in ("high", "critical"):
        return True
    if action_type in HIGH_RISK_ACTION_TYPES:
        return True
    return policy.require_approval


class ApprovalPolicyEngine:
    """Enforces tenant isolation, SoD, approver authorization, expiry, and policy validity."""

    def __init__(self) -> None:
        self._tenant_policies: dict[str, dict[str, ApprovalPolicy]] = {}
        self._active_policy_versions: dict[str, str] = {}

    def set_policy(
        self,
        tenant_id: str,
        action_type: str,
        policy: ApprovalPolicy,
    ) -> None:
        """Configures a tenant-specific policy override for an action type."""
        self._tenant_policies.setdefault(tenant_id, {})[action_type] = policy
        self._active_policy_versions[f"{tenant_id}:{action_type}"] = policy.policy_version

    def invalidate_policy_version(self, tenant_id: str, action_type: str, new_version: str) -> None:
        """Advances the active policy version for an action so older pending/approved requests invalidate."""
        self._active_policy_versions[f"{tenant_id}:{action_type}"] = new_version
        existing = self.resolve_policy(tenant_id, action_type)
        self._tenant_policies.setdefault(tenant_id, {})[action_type] = ApprovalPolicy(
            policy_version=new_version,
            require_approval=existing.require_approval,
            required_approvals=existing.required_approvals,
            allow_self_approval=existing.allow_self_approval,
            require_distinct_approvers=existing.require_distinct_approvers,
            max_approval_age_seconds=existing.max_approval_age_seconds,
            allowed_approver_roles=existing.allowed_approver_roles,
        )

    def resolve_policy(self, tenant_id: str, action_type: str) -> ApprovalPolicy:
        """Resolves the authoritative server-side ApprovalPolicy for `(tenant_id, action_type)`."""
        tenant_map = self._tenant_policies.get(tenant_id, {})
        if action_type in tenant_map:
            return tenant_map[action_type]
        return DEFAULT_ACTION_POLICIES.get(action_type, ApprovalPolicy())

    def requires_approval(
        self,
        tenant_id: str,
        action_type: str,
        risk_level: str,
        context: ApprovalSecurityContext,
    ) -> bool:
        policy = self.resolve_policy(tenant_id, action_type)
        return evaluate_approval_policy(action_type, risk_level, context.normalized_roles, policy)

    def validate_request_creation(
        self,
        *,
        context: ApprovalSecurityContext,
        required_approvals: int,
        expires_at: datetime,
        now: datetime | None = None,
    ) -> None:
        """Validates quorum and expiry bounds before creating an approval request."""
        ref_now = now or utc_now()
        if required_approvals < 1:
            raise ApprovalQuorumInvalidError("required_approvals must be at least 1.")
        if expires_at <= ref_now:
            raise ApprovalQuorumInvalidError("expires_at must be in the future.")
        if not context.tenant_id or not context.user_id:
            raise ApprovalAccessDeniedError("Missing verified tenant or user identity.")

    def validate_tenant_access(
        self,
        request: ApprovalRequestRecord,
        context: ApprovalSecurityContext,
    ) -> None:
        """Enforces strict zero-trust tenant boundary."""
        if request.tenant_id != context.tenant_id:
            raise ApprovalTenantViolationError(
                f"Tenant '{context.tenant_id}' cannot access approval '{request.approval_id}'."
            )

    def validate_approver(
        self,
        *,
        actor: ApprovalSecurityContext,
        request: ApprovalRequestRecord,
        now: datetime | None = None,
    ) -> None:
        """Validates tenant, policy version, expiry, SoD, and approver roles."""
        self.validate_tenant_access(request, actor)
        ref_now = now or utc_now()
        if request.expires_at <= ref_now:
            raise ApprovalExpiredError(request.approval_id)

        policy = self.resolve_policy(request.tenant_id, request.action_type)
        active_version = self._active_policy_versions.get(
            f"{request.tenant_id}:{request.action_type}",
            policy.policy_version,
        )
        if request.policy_version != active_version:
            raise ApprovalPolicyInvalidatedError(
                request.approval_id,
                f"Policy version '{request.policy_version}' superseded by '{active_version}'.",
            )

        # Separation of duties: requester cannot approve/decide their own request unless explicitly allowed
        if not policy.allow_self_approval and actor.user_id == request.requester_id:
            raise ApprovalSelfApprovalError(request.approval_id, actor.user_id)

        # Role authorization: check allowed roles from request/policy + admin privilege
        allowed_roles = {r.strip().lower() for r in (request.allowed_approver_roles or []) if r}
        if not allowed_roles:
            allowed_roles = set(policy.allowed_approver_roles)
        if not actor.is_admin and not (actor.normalized_roles & allowed_roles):
            raise ApprovalAccessDeniedError(
                f"User '{actor.user_id}' lacks an authorized approver role ({sorted(allowed_roles)})."
            )

    def validate_cancellation(
        self,
        *,
        actor: ApprovalSecurityContext,
        request: ApprovalRequestRecord,
    ) -> None:
        """Allows cancellation only by the original requester or a tenant admin."""
        self.validate_tenant_access(request, actor)
        if actor.user_id != request.requester_id and not actor.is_admin:
            raise ApprovalAccessDeniedError(
                "Only the requester or an administrator may cancel a pending approval."
            )

    def validate_for_execution(
        self,
        *,
        request: ApprovalRequestRecord,
        actor: ApprovalSecurityContext,
        now: datetime | None = None,
    ) -> None:
        """Revalidates tenant, status, expiry, quorum, and policy version immediately before execution."""
        self.validate_tenant_access(request, actor)
        ref_now = now or utc_now()
        if request.expires_at <= ref_now:
            raise ApprovalExpiredError(request.approval_id)
        if request.approval_count < request.required_approvals:
            raise ApprovalAccessDeniedError(
                f"Approval '{request.approval_id}' has not satisfied quorum ({request.approval_count}/{request.required_approvals})."
            )
        policy = self.resolve_policy(request.tenant_id, request.action_type)
        active_version = self._active_policy_versions.get(
            f"{request.tenant_id}:{request.action_type}",
            policy.policy_version,
        )
        if request.policy_version != active_version:
            raise ApprovalPolicyInvalidatedError(
                request.approval_id,
                f"Policy version '{request.policy_version}' superseded by '{active_version}'.",
            )
