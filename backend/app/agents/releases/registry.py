"""Release lifecycle state machine."""

from __future__ import annotations

from backend.app.agents.releases.contracts import ReleaseStatus

ALLOWED_RELEASE_TRANSITIONS: dict[ReleaseStatus, frozenset[ReleaseStatus]] = {
    "draft": frozenset({"validating", "rejected"}),
    "validating": frozenset({"validated", "failed", "rejected"}),
    "validated": frozenset({"staged", "approved", "deploying", "rejected"}),
    "staged": frozenset({"approved", "deploying", "rejected", "failed"}),
    "approved": frozenset({"deploying", "active", "rejected"}),
    "deploying": frozenset({"active", "paused", "failed", "rolled_back"}),
    "active": frozenset({"paused", "rolled_back"}),
    "paused": frozenset({"deploying", "active", "rolled_back"}),
    "failed": frozenset({"rolled_back"}),
    "rejected": frozenset(),
    "rolled_back": frozenset({"deploying", "active"}),
}


def validate_release_transition(current: ReleaseStatus, target: ReleaseStatus) -> None:
    if current == target:
        return
    if target not in ALLOWED_RELEASE_TRANSITIONS.get(current, frozenset()):
        raise ValueError(f"Invalid release transition from '{current}' to '{target}'.")
