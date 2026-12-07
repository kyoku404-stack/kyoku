"""Compatibility-checked non-destructive pointer rollback."""

from __future__ import annotations

from backend.app.agents.errors import DeploymentIncompatibleError
from backend.app.agents.releases.compatibility import verify_release_compatibility
from backend.app.agents.releases.contracts import AgentReleaseManifest


def validate_rollback_target(
    *,
    deployment_id: str,
    previous_manifest: AgentReleaseManifest | None,
    supported_tools: set[str] | None = None,
) -> AgentReleaseManifest:
    """Verify the previous release exists and remains compatible before switching pointer."""
    if previous_manifest is None:
        raise DeploymentIncompatibleError(
            deployment_id, "No previous release recorded for rollback."
        )
    verify_release_compatibility(previous_manifest, supported_tools=supported_tools)
    return previous_manifest
