"""Unit tests for Phase 4.18 Member 3: Canary routing, health thresholds, pinning & rollback."""

from __future__ import annotations

from backend.app.agents.deployments import (
    Deployment,
    evaluate_release_health,
    next_rollout_percentage,
    pin_execution_metadata,
    route_execution_release,
)
from backend.app.agents.releases import build_release_manifest


def test_canary_progression_and_deterministic_routing() -> None:
    assert next_rollout_percentage(5, "canary") == 25
    assert next_rollout_percentage(25, "canary") == 50
    assert next_rollout_percentage(50, "canary") == 100

    dep = Deployment(
        deployment_id="dep_1",
        target_id="research-agent",
        environment="production",
        release_id="research-agent-1.1.0",
        status="deploying",
        rollout_percentage=25,
        previous_release_id="research-agent-1.0.0",
    )
    routed = {route_execution_release(deployment=dep, execution_key=f"exec-{i}") for i in range(40)}
    assert "research-agent-1.1.0" in routed
    assert "research-agent-1.0.0" in routed


def test_health_regression_respects_min_sample_size() -> None:
    # Low sample size should not trigger premature rollback
    healthy_low_vol, _ = evaluate_release_health(
        error_rate=0.50,
        citation_accuracy=0.50,
        p95_latency_ms=1200.0,
        sample_size=5,
        min_sample_size=20,
    )
    assert healthy_low_vol is True

    # Sufficient sample size with citation regression triggers unhealthy
    healthy_reg, msg = evaluate_release_health(
        error_rate=0.02,
        citation_accuracy=0.62,
        p95_latency_ms=800.0,
        sample_size=50,
        min_sample_size=20,
    )
    assert healthy_reg is False
    assert "citation_accuracy" in msg


def test_execution_pinning_resolves_from_trusted_manifest() -> None:
    manifest = build_release_manifest(
        tenant_id="tenant-a",
        agent_id="research-agent",
        version="1.0.0",
        prompt_text="Stable prompt",
        config={},
        tool_versions=["knowledge.search@1.4.0"],
        workflow_version="financial-research-2.1.0",
        created_by="dev-1",
    )
    dep = Deployment(
        deployment_id="dep_1",
        target_id="research-agent",
        environment="production",
        release_id="research-agent-1.0.0",
        status="active",
        rollout_percentage=100,
        previous_release_id=None,
    )
    pinned = pin_execution_metadata(deployment=dep, resolved_manifest=manifest)
    assert pinned.agent_release_id == "research-agent-1.0.0"
    assert pinned.workflow_release_id == "financial-research-2.1.0"
    assert pinned.tool_versions == {"knowledge.search": "1.4.0"}
