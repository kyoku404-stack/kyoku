"""Unit tests for Phase 4.18 Member 1: Release manifest, digests, compatibility & lifecycle."""

from __future__ import annotations

import pytest

from backend.app.agents.errors import DeploymentIncompatibleError
from backend.app.agents.releases import (
    build_release_manifest,
    validate_release_transition,
    verify_release_compatibility,
)


def test_altered_artifact_produces_different_digest_and_is_frozen() -> None:
    m1 = build_release_manifest(
        tenant_id="tenant-a",
        agent_id="research-agent",
        version="1.0.0",
        prompt_text="Retrieve and cite sources accurately.",
        config={"temperature": 0.1},
        tool_versions=["knowledge.search@1.4.0"],
        workflow_version="2.0.0",
        created_by="dev-1",
    )
    m2 = build_release_manifest(
        tenant_id="tenant-a",
        agent_id="research-agent",
        version="1.0.0",
        prompt_text="Retrieve and cite sources accurately! (mutated)",
        config={"temperature": 0.1},
        tool_versions=["knowledge.search@1.4.0"],
        workflow_version="2.0.0",
        created_by="dev-1",
    )
    assert m1.prompt_digest != m2.prompt_digest
    assert m1.artifact_digest != m2.artifact_digest
    with pytest.raises(AttributeError):
        m1.version = "2.0.0"  # type: ignore[misc]


def test_compatibility_blocks_unsupported_tools_on_rollback() -> None:
    m1 = build_release_manifest(
        tenant_id="tenant-a",
        agent_id="research-agent",
        version="1.0.0",
        prompt_text="Prompt",
        config={},
        tool_versions=["legacy.tool@0.9.0"],
        workflow_version=None,
        created_by="dev-1",
    )
    with pytest.raises(DeploymentIncompatibleError):
        verify_release_compatibility(m1, supported_tools={"knowledge.search"})


def test_release_lifecycle_transitions() -> None:
    validate_release_transition("draft", "validating")
    validate_release_transition("validating", "validated")
    validate_release_transition("validated", "staged")
    validate_release_transition("staged", "approved")
    validate_release_transition("approved", "deploying")
    validate_release_transition("deploying", "active")
    with pytest.raises(ValueError):
        validate_release_transition("rejected", "active")
