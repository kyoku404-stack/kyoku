"""Versioned governance policy & requirement registry."""

from __future__ import annotations

from dataclasses import replace

from backend.app.agents.governance.contracts import GovernanceRequirement
from backend.app.agents.governance.requirements import DEFAULT_GOVERNANCE_REQUIREMENTS


class GovernancePolicyRegistry:
    """In-memory versioned registry of governance requirements."""

    def __init__(
        self,
        initial_requirements: tuple[GovernanceRequirement, ...] = DEFAULT_GOVERNANCE_REQUIREMENTS,
    ) -> None:
        self._versions: dict[str, list[GovernanceRequirement]] = {}
        for req in initial_requirements:
            self._versions[req.requirement_id] = [req]

    def register_or_bump(self, requirement: GovernanceRequirement) -> GovernanceRequirement:
        """Register a new requirement or publish a monotonically incremented version."""
        history = self._versions.get(requirement.requirement_id)
        if not history:
            stored = replace(requirement, version=max(1, requirement.version))
            self._versions[requirement.requirement_id] = [stored]
            return stored
        next_version = history[-1].version + 1
        stored = replace(requirement, version=next_version)
        history.append(stored)
        return stored

    def get_latest(self, requirement_id: str) -> GovernanceRequirement | None:
        """Return the latest version of a requirement."""
        history = self._versions.get(requirement_id)
        return history[-1] if history else None

    def get_version(self, requirement_id: str, version: int) -> GovernanceRequirement | None:
        """Return a specific historical version of a requirement."""
        for item in self._versions.get(requirement_id, []):
            if item.version == version:
                return item
        return None

    def list_current(self, *, enabled_only: bool = True) -> list[GovernanceRequirement]:
        """List latest versions of all registered requirements."""
        results = [history[-1] for history in self._versions.values() if history]
        if enabled_only:
            results = [req for req in results if req.enabled]
        return sorted(results, key=lambda r: r.requirement_id)

    def current_catalog_version(self) -> int:
        """Return the aggregate catalog version across active requirements."""
        versions = [req.version for req in self.list_current(enabled_only=True)]
        return max(versions) if versions else 1
