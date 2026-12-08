"""Core Deployment & Execution Pinning contracts for Phase 4.18."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

DeploymentStatus = Literal[
    "pending",
    "deploying",
    "active",
    "paused",
    "failed",
    "rolled_back",
]
DeploymentStrategy = Literal["all_at_once", "canary", "manual"]


@dataclass(frozen=True)
class Deployment:
    """Environment-specific deployment record with optimistic revision locking."""

    deployment_id: str
    target_id: str
    environment: str
    release_id: str
    status: DeploymentStatus
    rollout_percentage: int
    previous_release_id: str | None
    tenant_id: str = ""
    strategy: DeploymentStrategy = "canary"
    revision: int = 1
    approval_id: str | None = None
    actor_id: str = ""
    created_at: str | None = None
    updated_at: str | None = None


@dataclass(frozen=True)
class DeploymentRevision:
    """Historical active-release pointer change record."""

    rev_id: str
    deployment_id: str
    revision: int
    release_id: str
    previous_release_id: str | None
    action: str
    actor_id: str
    created_at: str | None = None


@dataclass(frozen=True)
class DeploymentHealthSnapshot:
    """Health observation for canary & production regression detection."""

    health_id: str
    deployment_id: str
    release_id: str
    error_rate: float
    citation_accuracy: float
    p95_latency_ms: float
    sample_size: int
    healthy: bool
    incident_id: str | None = None
    created_at: str | None = None


@dataclass(frozen=True)
class ExecutionPinningMetadata:
    """Trusted version-pinned execution metadata resolved at execution start."""

    agent_release_id: str
    workflow_release_id: str | None
    tool_versions: dict[str, str] = field(default_factory=dict)
    deployment_id: str = ""
    environment: str = "production"
    extras: dict[str, Any] = field(default_factory=dict)
