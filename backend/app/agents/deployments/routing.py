"""Deterministic version routing and trusted execution version pinning."""

from __future__ import annotations

import hashlib

from backend.app.agents.deployments.models import Deployment, ExecutionPinningMetadata
from backend.app.agents.releases.contracts import AgentReleaseManifest


def route_execution_release(
    *,
    deployment: Deployment,
    execution_key: str,
) -> str:
    """Deterministically route an execution between candidate and previous release."""
    if deployment.status == "rolled_back" and deployment.previous_release_id:
        return deployment.previous_release_id
    if deployment.status == "paused" and deployment.previous_release_id:
        return deployment.previous_release_id
    if deployment.rollout_percentage >= 100 or not deployment.previous_release_id:
        return deployment.release_id
    if deployment.rollout_percentage <= 0:
        return deployment.previous_release_id

    bucket = int(hashlib.sha256(execution_key.encode("utf-8")).hexdigest()[:8], 16) % 100
    return (
        deployment.release_id
        if bucket < deployment.rollout_percentage
        else deployment.previous_release_id
    )


def pin_execution_metadata(
    *,
    deployment: Deployment,
    resolved_manifest: AgentReleaseManifest,
) -> ExecutionPinningMetadata:
    """Resolve immutable execution pinning metadata strictly from trusted deployment records."""
    tool_map: dict[str, str] = {}
    for spec in resolved_manifest.tool_versions:
        if "@" in spec:
            name, ver = spec.split("@", 1)
            tool_map[name] = ver
        else:
            tool_map[spec] = "1.0.0"

    return ExecutionPinningMetadata(
        agent_release_id=resolved_manifest.release_id,
        workflow_release_id=resolved_manifest.workflow_version,
        tool_versions=tool_map,
        deployment_id=deployment.deployment_id,
        environment=deployment.environment,
    )
