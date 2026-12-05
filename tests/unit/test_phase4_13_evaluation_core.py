"""KEEP Phase 4.13 Member 1 Unit Tests — Contracts, Datasets & Anti-Leakage Validation."""

from __future__ import annotations

import pytest

from backend.app.agents.errors import EvaluationCaseInvalidError, EvaluationDatasetNotFoundError
from backend.app.agents.evaluation.contracts import EvaluationCaseSpec
from backend.app.agents.evaluation.dataset_loader import validate_case_anti_leakage
from backend.app.agents.evaluation.dataset_registry import DatasetRegistry


def test_builtin_datasets_registered_and_isolated() -> None:
    registry = DatasetRegistry()
    summaries = registry.list_summaries()
    assert len(summaries) >= 7
    ids = {s.dataset_id for s in summaries}
    assert {
        "research_v1",
        "retrieval_v1",
        "planning_v1",
        "tool_use_v1",
        "collaboration_v1",
        "autonomy_v1",
        "security_v1",
    }.issubset(ids)

    research_ds = registry.get("research_v1")
    assert research_ds.version == "1.0.0"
    assert len(research_ds.cases) >= 3

    with pytest.raises(EvaluationDatasetNotFoundError):
        registry.get("nonexistent_v99")


def test_anti_leakage_rejects_expected_fields_in_task_payload() -> None:
    bad_case = EvaluationCaseSpec(
        case_id="leak-001",
        dataset_id="research_v1",
        dataset_version="1.0.0",
        category="research",
        task={
            "question": "What is retention?",
            "expected_answer_label": "leaked-label",
        },
    )
    with pytest.raises(EvaluationCaseInvalidError):
        validate_case_anti_leakage(bad_case)
