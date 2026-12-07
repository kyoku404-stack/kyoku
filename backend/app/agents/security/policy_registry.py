"""KEEP Phase 4.15 — Versioned Policy & Agent Grant Registry with Instant Invalidation."""

from __future__ import annotations

import threading

from backend.app.agents.security.policy_models import SecurityPolicyRecord


class PolicyRegistry:
    """Thread-safe cache of tenant policies and agent grants with immediate invalidation."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._policies: dict[str, list[SecurityPolicyRecord]] = {}
        self._agent_grants: dict[tuple[str, str], frozenset[str]] = {}

    def set_policies(self, tenant_id: str, policies: list[SecurityPolicyRecord]) -> None:
        with self._lock:
            self._policies[tenant_id] = [p.model_copy(deep=True) for p in policies]

    def get_policies(self, tenant_id: str) -> list[SecurityPolicyRecord]:
        with self._lock:
            return [p.model_copy(deep=True) for p in self._policies.get(tenant_id, ())]

    def invalidate_tenant(self, tenant_id: str) -> None:
        with self._lock:
            self._policies.pop(tenant_id, None)

    def set_agent_grants(self, tenant_id: str, agent_id: str, permissions: frozenset[str]) -> None:
        with self._lock:
            self._agent_grants[(tenant_id, agent_id)] = permissions

    def get_agent_grants(self, tenant_id: str, agent_id: str) -> frozenset[str] | None:
        with self._lock:
            return self._agent_grants.get((tenant_id, agent_id))
