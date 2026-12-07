"""Deterministic applicability rules for governance requirements."""

from __future__ import annotations

from collections.abc import Iterable

from backend.app.agents.governance.contracts import (
    GovernanceRequirement,
    GovernanceTarget,
)


def extract_target_tags(target: GovernanceTarget) -> set[str]:
    """Derive applicability tags from target_type and structured metadata."""
    tags = {target.target_type}
    meta = target.metadata or {}
    if meta.get("autonomy_level") in {"high", "autonomous", "full"} or meta.get("autonomous"):
        tags.add("autonomous")
    if meta.get("external_publishing"):
        tags.add("external_publishing")
    if meta.get("sensitive_data"):
        tags.add("sensitive_data")
    if meta.get("financial_data"):
        tags.add("sensitive_data")
    return tags


def calculate_applicable_requirements(
    target: GovernanceTarget,
    requirements: Iterable[GovernanceRequirement],
) -> list[GovernanceRequirement]:
    """Return all enabled requirements whose applicability rules match the target."""
    target_tags = extract_target_tags(target)
    matched: list[GovernanceRequirement] = []
    for req in requirements:
        if not req.enabled:
            continue
        if any(tag in target_tags for tag in req.applicable_to):
            matched.append(req)
    return sorted(matched, key=lambda r: r.requirement_id)
