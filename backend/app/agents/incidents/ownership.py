"""Incident ownership assignment helpers."""

from __future__ import annotations


def validate_owner_assignment(owner_id: str) -> str:
    """Validate and normalize an incident owner identifier."""
    cleaned = owner_id.strip()
    if not cleaned:
        raise ValueError("owner_id must be a non-empty identifier.")
    return cleaned
