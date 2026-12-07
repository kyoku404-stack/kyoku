"""Bounded recovery plan recommendations per incident category."""

from __future__ import annotations


def recommend_recovery_actions(category: str) -> list[str]:
    """Return bounded, allowlisted recovery steps for an incident category."""
    plans: dict[str, list[str]] = {
        "dependency": ["health_check_connector", "retry_execution", "resume_workflow"],
        "security": ["resume_workflow"],
        "availability": ["retry_execution", "resume_workflow"],
        "quality": ["resume_workflow"],
    }
    return plans.get(category, ["retry_execution", "resume_workflow"])
