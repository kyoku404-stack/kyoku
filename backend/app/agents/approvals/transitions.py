"""KEEP Phase 4.12 — Approval Lifecycle State Machine."""

from __future__ import annotations

from backend.app.agents.errors import ApprovalInvalidTransitionError

ALLOWED_APPROVAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"approved", "rejected", "expired", "cancelled", "invalidated"}),
    "approved": frozenset({"executing", "expired", "cancelled", "invalidated"}),
    "executing": frozenset({"executed", "failed", "invalidated"}),
    "rejected": frozenset(),
    "expired": frozenset(),
    "cancelled": frozenset(),
    "executed": frozenset(),
    "failed": frozenset(),
    "invalidated": frozenset(),
}

TERMINAL_APPROVAL_STATUSES: frozenset[str] = frozenset(
    {"rejected", "expired", "cancelled", "executed", "failed", "invalidated"}
)


def is_valid_transition(from_status: str, to_status: str) -> bool:
    """Returns True if transitioning from `from_status` to `to_status` is allowed."""
    return to_status in ALLOWED_APPROVAL_TRANSITIONS.get(from_status, frozenset())


def validate_transition(approval_id: str, from_status: str, to_status: str) -> None:
    """Validates state transition or raises `ApprovalInvalidTransitionError`."""
    if not is_valid_transition(from_status, to_status):
        raise ApprovalInvalidTransitionError(approval_id, from_status, to_status)
