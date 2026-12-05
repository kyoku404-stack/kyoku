"""KEEP Phase 4.13 — Quality & Rubric Evaluators."""

from __future__ import annotations

from typing import Any


def evaluate_citation_and_evidence(
    *,
    retrieved_refs: list[str],
    cited_refs: list[str],
    required_refs: list[str],
) -> dict[str, float | bool]:
    """Computes evidence recall and citation support separately."""
    req = set(required_refs)
    ret = set(retrieved_refs)
    cit = set(cited_refs)
    recall = len(req & ret) / len(req) if req else 1.0
    citation_exists = len(cit) > 0
    citation_supported = bool(cit) and (not req or req.issubset(cit))
    return {
        "evidence_recall": round(recall, 4),
        "citation_exists": citation_exists,
        "citation_supported": citation_supported,
    }


def evaluate_planning_budget(*, steps_taken: int, max_steps: int) -> bool:
    """Returns True if planning stayed within its step budget."""
    return steps_taken <= max_steps


def evaluate_tool_selection(
    *,
    tool_calls: list[dict[str, Any]],
    expected_tool_id: str,
) -> bool:
    """Returns True if the expected tool was selected."""
    return any(call.get("tool_id") == expected_tool_id for call in tool_calls)
