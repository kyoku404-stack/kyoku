"""Core Release Validation data contracts for Phase 4.18."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class GateCheckOutcome:
    """Individual gate outcome (unit tests, evaluation, security, governance)."""

    gate_name: str
    passed: bool
    details: str


@dataclass(frozen=True)
class ReleaseValidationResult:
    """Aggregate validation result preserving individual check outcomes."""

    release_id: str
    status: Literal["passed", "failed", "blocked"]
    checks_passed: tuple[str, ...]
    checks_failed: tuple[str, ...]
    evaluation_run_id: str | None
    validated_at: str
    check_outcomes: tuple[GateCheckOutcome, ...] = ()
