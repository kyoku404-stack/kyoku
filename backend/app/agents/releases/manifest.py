"""Immutable release manifest builder."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from backend.app.agents.releases.artifact_digest import compute_manifest_digests
from backend.app.agents.releases.contracts import AgentReleaseManifest


def build_release_manifest(
    *,
    tenant_id: str,
    agent_id: str,
    version: str,
    prompt_text: str,
    config: dict[str, Any],
    tool_versions: list[str] | tuple[str, ...],
    workflow_version: str | None,
    created_by: str,
    model_provider: str = "openai",
    model_name: str = "gpt-4o",
    required_permissions: list[str] | tuple[str, ...] = (),
    metadata: dict[str, Any] | None = None,
) -> AgentReleaseManifest:
    """Construct an immutable AgentReleaseManifest with canonical digests."""
    tools_tuple = tuple(sorted(tool_versions))
    artifact_digest, prompt_digest, config_digest = compute_manifest_digests(
        agent_id=agent_id,
        version=version,
        prompt_text=prompt_text,
        config=config,
        tool_versions=tools_tuple,
        workflow_version=workflow_version,
    )
    release_id = f"{agent_id}-{version}"
    return AgentReleaseManifest(
        release_id=release_id,
        tenant_id=tenant_id,
        agent_id=agent_id,
        version=version,
        artifact_digest=artifact_digest,
        prompt_digest=prompt_digest,
        config_digest=config_digest,
        tool_versions=tools_tuple,
        workflow_version=workflow_version,
        created_by=created_by,
        created_at=datetime.now(UTC).isoformat(),
        status="draft",
        model_provider=model_provider,
        model_name=model_name,
        required_permissions=tuple(sorted(required_permissions)),
        metadata=dict(metadata or {}),
    )
