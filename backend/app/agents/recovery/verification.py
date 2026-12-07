"""Recovery verification helpers before closing/resolving incidents."""

from __future__ import annotations

from typing import Any


def evaluate_recovery_verification(
    *,
    checks: dict[str, Any] | None = None,
    passed: bool = True,
) -> tuple[bool, str]:
    """Evaluate structured verification checks before allowing incident resolution."""
    check_map = checks or {}
    if not passed:
        return False, "Verification explicitly marked as failed."
    if check_map and any(v is False for v in check_map.values()):
        failed_keys = [k for k, v in check_map.items() if v is False]
        return False, f"Verification checks failed: {', '.join(failed_keys)}"
    return True, "All recovery verification checks passed."
