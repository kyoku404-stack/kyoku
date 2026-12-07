"""Canary and progressive rollout helpers."""

from __future__ import annotations

from backend.app.agents.deployments.models import DeploymentStrategy

CANARY_STAGES: tuple[int, ...] = (5, 25, 50, 100)


def initial_rollout_percentage(strategy: DeploymentStrategy) -> int:
    if strategy == "all_at_once":
        return 100
    if strategy == "canary":
        return CANARY_STAGES[0]
    return 0


def next_rollout_percentage(current_percentage: int, strategy: DeploymentStrategy) -> int:
    if strategy == "all_at_once":
        return 100
    if strategy == "canary":
        for pct in CANARY_STAGES:
            if pct > current_percentage:
                return pct
        return 100
    return 100
