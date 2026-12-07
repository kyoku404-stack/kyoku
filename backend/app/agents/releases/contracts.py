"""Core Release Registry data contracts for Phase 4.18."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

ReleaseStatus = Literal[
    "draft",
    "validating",
    "validated",
    "staged",
    "approved",
    "deploying",
    "active",
    "rejected",
    "failed",
    "paused",
    "rolled_back",
]


@dataclass(frozen=True)
class AgentReleaseManifest:
    """Immutable agent release manifest with canonical content digests."""

    agent_id: str
    version: str
    artifact_digest: str
    prompt_digest: str
    config_digest: str
    tool_versions: tuple[str, ...]
    workflow_version: str | None
    created_by: str
    created_at: str
    release_id: str = ""
    tenant_id: str = ""
    status: ReleaseStatus = "draft"
    model_provider: str = "openai"
    model_name: str = "gpt-4o"
    required_permissions: tuple[str, ...] = ()
    contract_version: str = "1.0"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkflowRelease:
    """Immutable workflow release record linking pinned agent releases."""

    workflow_release_id: str
    tenant_id: str
    workflow_id: str
    version: str
    graph_digest: str
    agent_release_ids: tuple[str, ...]
    created_by: str
    created_at: str
