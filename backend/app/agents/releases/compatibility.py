"""Compatibility verification for deployments and rollbacks."""

from __future__ import annotations

from backend.app.agents.errors import DeploymentIncompatibleError
from backend.app.agents.releases.contracts import AgentReleaseManifest


def verify_release_compatibility(
    manifest: AgentReleaseManifest,
    *,
    supported_tools: set[str] | None = None,
    allowed_permissions: set[str] | None = None,
) -> None:
    """Ensure a release's tool dependencies & permissions remain compatible before deployment/rollback."""
    if supported_tools is not None:
        for tool_spec in manifest.tool_versions:
            tool_name = tool_spec.split("@")[0].split(":")[0]
            if tool_name not in supported_tools:
                raise DeploymentIncompatibleError(
                    manifest.release_id,
                    f"Required tool '{tool_spec}' is no longer supported.",
                )

    if allowed_permissions is not None:
        missing = set(manifest.required_permissions) - allowed_permissions
        if missing:
            raise DeploymentIncompatibleError(
                manifest.release_id,
                f"Required permissions not permitted: {sorted(missing)}",
            )
