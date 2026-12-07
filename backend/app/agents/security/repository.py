"""KEEP Phase 4.15 — Agent Security Repository Interfaces, In-Memory & SQLAlchemy Implementations."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import UTC, datetime

from backend.app.agents.errors import AgentSecurityPolicyNotFoundError
from backend.app.agents.security.identities import PrincipalAssignmentRecord
from backend.app.agents.security.policy_models import (
    SecurityAlertRecord,
    SecurityAuditEventRecord,
    SecurityPolicyCreate,
    SecurityPolicyRecord,
    SecurityPolicyUpdate,
    new_policy_id,
    utc_now,
)
from backend.app.models.agent_security import (
    SecurityAlertModel,
    SecurityAuditEventModel,
    SecurityPolicyModel,
    SecurityPrincipalAssignmentModel,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


class BaseAgentSecurityRepository(ABC):
    """Abstract durable store for agent security policies, assignments, audit events & alerts."""

    @abstractmethod
    async def list_policies(self, tenant_id: str) -> list[SecurityPolicyRecord]:
        pass

    @abstractmethod
    async def create_policy(
        self,
        tenant_id: str,
        payload: SecurityPolicyCreate,
        updated_by: str,
    ) -> SecurityPolicyRecord:
        pass

    @abstractmethod
    async def update_policy(
        self,
        tenant_id: str,
        policy_id: str,
        payload: SecurityPolicyUpdate,
        updated_by: str,
    ) -> SecurityPolicyRecord:
        pass

    @abstractmethod
    async def get_agent_permissions(self, tenant_id: str, agent_id: str) -> list[str] | None:
        pass

    @abstractmethod
    async def set_agent_permissions(
        self,
        tenant_id: str,
        agent_id: str,
        permissions: list[str],
        resource_scope: str | None = None,
    ) -> PrincipalAssignmentRecord:
        pass

    @abstractmethod
    async def add_audit_event(self, event: SecurityAuditEventRecord) -> SecurityAuditEventRecord:
        pass

    @abstractmethod
    async def list_audit_events(
        self,
        tenant_id: str,
        *,
        principal_id: str | None = None,
        decision: str | None = None,
        limit: int = 100,
    ) -> list[SecurityAuditEventRecord]:
        pass

    @abstractmethod
    async def add_alert(self, alert: SecurityAlertRecord) -> SecurityAlertRecord:
        pass

    @abstractmethod
    async def list_alerts(self, tenant_id: str, limit: int = 100) -> list[SecurityAlertRecord]:
        pass


class InMemoryAgentSecurityRepository(BaseAgentSecurityRepository):
    """Async-safe in-memory repository for unit testing."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._policies: dict[str, SecurityPolicyRecord] = {}
        self._agent_grants: dict[tuple[str, str], PrincipalAssignmentRecord] = {}
        self._audit_events: list[SecurityAuditEventRecord] = []
        self._alerts: list[SecurityAlertRecord] = []

    async def list_policies(self, tenant_id: str) -> list[SecurityPolicyRecord]:
        async with self._lock:
            return [p.model_copy(deep=True) for p in self._policies.values() if p.tenant_id == tenant_id]

    async def create_policy(
        self,
        tenant_id: str,
        payload: SecurityPolicyCreate,
        updated_by: str,
    ) -> SecurityPolicyRecord:
        async with self._lock:
            rec = SecurityPolicyRecord(
                policy_id=new_policy_id(),
                tenant_id=tenant_id,
                version=1,
                effect=payload.effect,
                action=payload.action,
                resource_type=payload.resource_type,
                conditions=dict(payload.conditions),
                enabled=payload.enabled,
                updated_by=updated_by,
                updated_at=utc_now(),
            )
            self._policies[rec.policy_id] = rec
            return rec.model_copy(deep=True)

    async def update_policy(
        self,
        tenant_id: str,
        policy_id: str,
        payload: SecurityPolicyUpdate,
        updated_by: str,
    ) -> SecurityPolicyRecord:
        async with self._lock:
            rec = self._policies.get(policy_id)
            if rec is None or rec.tenant_id != tenant_id:
                raise AgentSecurityPolicyNotFoundError(policy_id)
            if payload.effect is not None:
                rec.effect = payload.effect
            if payload.action is not None:
                rec.action = payload.action
            if payload.resource_type is not None:
                rec.resource_type = payload.resource_type
            if payload.conditions is not None:
                rec.conditions = dict(payload.conditions)
            if payload.enabled is not None:
                rec.enabled = payload.enabled
            rec.version += 1
            rec.updated_by = updated_by
            rec.updated_at = utc_now()
            return rec.model_copy(deep=True)

    async def get_agent_permissions(self, tenant_id: str, agent_id: str) -> list[str] | None:
        async with self._lock:
            assign = self._agent_grants.get((tenant_id, agent_id))
            return list(assign.explicit_permissions) if assign else None

    async def set_agent_permissions(
        self,
        tenant_id: str,
        agent_id: str,
        permissions: list[str],
        resource_scope: str | None = None,
    ) -> PrincipalAssignmentRecord:
        async with self._lock:
            rec = PrincipalAssignmentRecord(
                assignment_id=f"asg_{tenant_id}_{agent_id}",
                tenant_id=tenant_id,
                principal_id=agent_id,
                explicit_permissions=list(permissions),
                resource_scope=resource_scope,
            )
            self._agent_grants[(tenant_id, agent_id)] = rec
            return rec.model_copy(deep=True)

    async def add_audit_event(self, event: SecurityAuditEventRecord) -> SecurityAuditEventRecord:
        async with self._lock:
            copy_ev = event.model_copy(deep=True)
            self._audit_events.append(copy_ev)
            return copy_ev.model_copy(deep=True)

    async def list_audit_events(
        self,
        tenant_id: str,
        *,
        principal_id: str | None = None,
        decision: str | None = None,
        limit: int = 100,
    ) -> list[SecurityAuditEventRecord]:
        async with self._lock:
            items = [e for e in self._audit_events if e.tenant_id == tenant_id]
            if principal_id:
                items = [e for e in items if e.principal_id == principal_id]
            if decision:
                items = [e for e in items if e.decision == decision]
            items.sort(key=lambda e: e.created_at, reverse=True)
            return [e.model_copy(deep=True) for e in items[:limit]]

    async def add_alert(self, alert: SecurityAlertRecord) -> SecurityAlertRecord:
        async with self._lock:
            copy_a = alert.model_copy(deep=True)
            self._alerts.append(copy_a)
            return copy_a.model_copy(deep=True)

    async def list_alerts(self, tenant_id: str, limit: int = 100) -> list[SecurityAlertRecord]:
        async with self._lock:
            items = [a for a in self._alerts if a.tenant_id == tenant_id]
            items.sort(key=lambda a: a.created_at, reverse=True)
            return [a.model_copy(deep=True) for a in items[:limit]]


class SqlAlchemyAgentSecurityRepository(BaseAgentSecurityRepository):
    """PostgreSQL/SQLAlchemy repository for Phase 4.15 security records."""

    def __init__(self, session_factory: Callable[[], AsyncSession]) -> None:
        self._session_factory = session_factory

    @staticmethod
    def _to_policy(row: SecurityPolicyModel) -> SecurityPolicyRecord:
        return SecurityPolicyRecord(
            policy_id=row.policy_id,
            tenant_id=row.tenant_id,
            version=row.version,
            effect=row.effect,  # type: ignore[arg-type]
            action=row.action,
            resource_type=row.resource_type,
            conditions=dict(row.conditions or {}),
            enabled=row.enabled,
            updated_by=row.updated_by,
            updated_at=_ensure_utc(row.updated_at) or utc_now(),
        )

    async def list_policies(self, tenant_id: str) -> list[SecurityPolicyRecord]:
        async with self._session_factory() as session:
            rows = list(
                (
                    await session.execute(
                        select(SecurityPolicyModel).where(SecurityPolicyModel.tenant_id == tenant_id)
                    )
                )
                .scalars()
                .all()
            )
            return [self._to_policy(r) for r in rows]

    async def create_policy(
        self,
        tenant_id: str,
        payload: SecurityPolicyCreate,
        updated_by: str,
    ) -> SecurityPolicyRecord:
        async with self._session_factory() as session:
            row = SecurityPolicyModel(
                policy_id=new_policy_id(),
                tenant_id=tenant_id,
                version=1,
                effect=payload.effect,
                action=payload.action,
                resource_type=payload.resource_type,
                conditions=dict(payload.conditions),
                enabled=payload.enabled,
                updated_by=updated_by,
                updated_at=utc_now(),
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)
            return self._to_policy(row)

    async def update_policy(
        self,
        tenant_id: str,
        policy_id: str,
        payload: SecurityPolicyUpdate,
        updated_by: str,
    ) -> SecurityPolicyRecord:
        async with self._session_factory() as session:
            row = (
                await session.execute(
                    select(SecurityPolicyModel).where(
                        SecurityPolicyModel.policy_id == policy_id,
                        SecurityPolicyModel.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                raise AgentSecurityPolicyNotFoundError(policy_id)
            if payload.effect is not None:
                row.effect = payload.effect
            if payload.action is not None:
                row.action = payload.action
            if payload.resource_type is not None:
                row.resource_type = payload.resource_type
            if payload.conditions is not None:
                row.conditions = dict(payload.conditions)
            if payload.enabled is not None:
                row.enabled = payload.enabled
            row.version += 1
            row.updated_by = updated_by
            row.updated_at = utc_now()
            await session.commit()
            await session.refresh(row)
            return self._to_policy(row)

    async def get_agent_permissions(self, tenant_id: str, agent_id: str) -> list[str] | None:
        async with self._session_factory() as session:
            row = (
                await session.execute(
                    select(SecurityPrincipalAssignmentModel).where(
                        SecurityPrincipalAssignmentModel.tenant_id == tenant_id,
                        SecurityPrincipalAssignmentModel.principal_id == agent_id,
                    )
                )
            ).scalar_one_or_none()
            return list(row.explicit_permissions or []) if row else None

    async def set_agent_permissions(
        self,
        tenant_id: str,
        agent_id: str,
        permissions: list[str],
        resource_scope: str | None = None,
    ) -> PrincipalAssignmentRecord:
        async with self._session_factory() as session:
            row = (
                await session.execute(
                    select(SecurityPrincipalAssignmentModel).where(
                        SecurityPrincipalAssignmentModel.tenant_id == tenant_id,
                        SecurityPrincipalAssignmentModel.principal_id == agent_id,
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                row = SecurityPrincipalAssignmentModel(
                    assignment_id=f"asg_{tenant_id[:8]}_{agent_id}",
                    tenant_id=tenant_id,
                    principal_id=agent_id,
                    explicit_permissions=list(permissions),
                    resource_scope=resource_scope,
                )
                session.add(row)
            else:
                row.explicit_permissions = list(permissions)
                row.resource_scope = resource_scope
            await session.commit()
            return PrincipalAssignmentRecord(
                assignment_id=row.assignment_id,
                tenant_id=row.tenant_id,
                principal_id=row.principal_id,
                explicit_permissions=list(row.explicit_permissions or []),
                resource_scope=row.resource_scope,
            )

    async def add_audit_event(self, event: SecurityAuditEventRecord) -> SecurityAuditEventRecord:
        async with self._session_factory() as session:
            session.add(
                SecurityAuditEventModel(
                    event_id=event.event_id,
                    tenant_id=event.tenant_id,
                    principal_id=event.principal_id,
                    agent_id=event.agent_id,
                    execution_id=event.execution_id,
                    action=event.action,
                    resource_type=event.resource_type,
                    resource_id=event.resource_id,
                    decision=event.decision,
                    policy_id=event.policy_id,
                    policy_version=event.policy_version,
                    reason_code=event.reason_code,
                    correlation_id=event.correlation_id,
                    details=dict(event.details),
                    created_at=event.created_at,
                )
            )
            await session.commit()
            return event.model_copy(deep=True)

    async def list_audit_events(
        self,
        tenant_id: str,
        *,
        principal_id: str | None = None,
        decision: str | None = None,
        limit: int = 100,
    ) -> list[SecurityAuditEventRecord]:
        async with self._session_factory() as session:
            stmt = select(SecurityAuditEventModel).where(SecurityAuditEventModel.tenant_id == tenant_id)
            if principal_id:
                stmt = stmt.where(SecurityAuditEventModel.principal_id == principal_id)
            if decision:
                stmt = stmt.where(SecurityAuditEventModel.decision == decision)
            stmt = stmt.order_by(SecurityAuditEventModel.created_at.desc()).limit(limit)
            rows = list((await session.execute(stmt)).scalars().all())
            return [
                SecurityAuditEventRecord(
                    event_id=r.event_id,
                    tenant_id=r.tenant_id,
                    principal_id=r.principal_id,
                    agent_id=r.agent_id,
                    execution_id=r.execution_id,
                    action=r.action,
                    resource_type=r.resource_type,
                    resource_id=r.resource_id,
                    decision=r.decision,  # type: ignore[arg-type]
                    policy_id=r.policy_id,
                    policy_version=r.policy_version,
                    reason_code=r.reason_code,
                    correlation_id=r.correlation_id,
                    details=dict(r.details or {}),
                    created_at=_ensure_utc(r.created_at) or utc_now(),
                )
                for r in rows
            ]

    async def add_alert(self, alert: SecurityAlertRecord) -> SecurityAlertRecord:
        async with self._session_factory() as session:
            session.add(
                SecurityAlertModel(
                    alert_id=alert.alert_id,
                    tenant_id=alert.tenant_id,
                    rule_id=alert.rule_id,
                    severity=alert.severity,
                    principal_id=alert.principal_id,
                    execution_id=alert.execution_id,
                    status=alert.status,
                    message=alert.message,
                    details=dict(alert.details),
                    created_at=alert.created_at,
                )
            )
            await session.commit()
            return alert.model_copy(deep=True)

    async def list_alerts(self, tenant_id: str, limit: int = 100) -> list[SecurityAlertRecord]:
        async with self._session_factory() as session:
            rows = list(
                (
                    await session.execute(
                        select(SecurityAlertModel)
                        .where(SecurityAlertModel.tenant_id == tenant_id)
                        .order_by(SecurityAlertModel.created_at.desc())
                        .limit(limit)
                    )
                )
                .scalars()
                .all()
            )
            return [
                SecurityAlertRecord(
                    alert_id=r.alert_id,
                    tenant_id=r.tenant_id,
                    rule_id=r.rule_id,
                    severity=r.severity,  # type: ignore[arg-type]
                    principal_id=r.principal_id,
                    execution_id=r.execution_id,
                    status=r.status,  # type: ignore[arg-type]
                    message=r.message,
                    details=dict(r.details or {}),
                    created_at=_ensure_utc(r.created_at) or utc_now(),
                )
                for r in rows
            ]
