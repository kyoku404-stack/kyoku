"""Evidence collector integrating Phase 4.12, 4.13, 4.14 & 4.15 KEEP records."""

from __future__ import annotations

from backend.app.agents.errors import (
    GovernanceEvidenceInvalidError,
    GovernanceTenantMismatchError,
)
from backend.app.models.agent_approvals import ApprovalRequestModel
from backend.app.models.agent_evaluation import EvaluationRunModel
from backend.app.models.agent_observability import ExecutionDiagnosticModel
from backend.app.models.agent_security import (
    SecurityAuditEventModel,
    SecurityPolicyModel,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def verify_source_record_tenant(
    session: AsyncSession,
    *,
    source_type: str,
    source_record_id: str,
    expected_tenant_id: str,
) -> str | None:
    """Check underlying KEEP tables if the source_record_id exists, enforcing tenant match.

    Returns the source tenant_id when a matching DB record exists, or None when referencing
    an external/synthetic ID in unit tests. Raises GovernanceTenantMismatchError if the
    underlying KEEP record exists in another tenant.
    """
    model_map = {
        "evaluation": (EvaluationRunModel, EvaluationRunModel.run_id),
        "security_policy": (SecurityPolicyModel, SecurityPolicyModel.policy_id),
        "security_audit": (SecurityAuditEventModel, SecurityAuditEventModel.event_id),
        "approval": (ApprovalRequestModel, ApprovalRequestModel.approval_id),
        "observability": (ExecutionDiagnosticModel, ExecutionDiagnosticModel.execution_id),
    }
    entry = model_map.get(source_type)
    if entry is None:
        if source_type == "research":
            return expected_tenant_id
        raise GovernanceEvidenceInvalidError(f"Unsupported evidence source_type '{source_type}'.")

    model_cls, id_col = entry
    stmt = select(model_cls.tenant_id).where(id_col == source_record_id).limit(1)
    found_tenant = (await session.execute(stmt)).scalar_one_or_none()
    if found_tenant is not None and str(found_tenant) != expected_tenant_id:
        raise GovernanceTenantMismatchError(
            f"Source {source_type} record '{source_record_id}' belongs to another tenant."
        )
    return str(found_tenant) if found_tenant is not None else expected_tenant_id
