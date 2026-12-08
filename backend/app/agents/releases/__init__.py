"""Phase 4.18 Agent Release Registry package."""

from backend.app.agents.releases.artifact_digest import (
    compute_canonical_digest,
    compute_manifest_digests,
)
from backend.app.agents.releases.compatibility import verify_release_compatibility
from backend.app.agents.releases.contracts import (
    AgentReleaseManifest,
    ReleaseStatus,
    WorkflowRelease,
)
from backend.app.agents.releases.manifest import build_release_manifest
from backend.app.agents.releases.registry import (
    ALLOWED_RELEASE_TRANSITIONS,
    validate_release_transition,
)

__all__ = [
    "ALLOWED_RELEASE_TRANSITIONS",
    "AgentReleaseManifest",
    "ReleaseStatus",
    "WorkflowRelease",
    "build_release_manifest",
    "compute_canonical_digest",
    "compute_manifest_digests",
    "validate_release_transition",
    "verify_release_compatibility",
]
