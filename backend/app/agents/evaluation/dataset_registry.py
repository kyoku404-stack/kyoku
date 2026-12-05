"""KEEP Phase 4.13 — Versioned Evaluation Dataset Registry."""

from __future__ import annotations

from backend.app.agents.errors import EvaluationDatasetNotFoundError
from backend.app.agents.evaluation.contracts import (
    EvaluationDatasetRecord,
    EvaluationDatasetSummary,
)
from backend.app.agents.evaluation.dataset_loader import (
    build_builtin_datasets,
    validate_case_anti_leakage,
)


class DatasetRegistry:
    """In-process registry for versioned evaluation benchmark datasets."""

    def __init__(self, initial_datasets: list[EvaluationDatasetRecord] | None = None) -> None:
        self._datasets: dict[str, EvaluationDatasetRecord] = {}
        for ds in initial_datasets if initial_datasets is not None else build_builtin_datasets():
            self.register(ds)

    def register(self, dataset: EvaluationDatasetRecord) -> None:
        for case in dataset.cases:
            validate_case_anti_leakage(case)
        self._datasets[dataset.dataset_id] = dataset

    def get(self, dataset_id: str) -> EvaluationDatasetRecord:
        ds = self._datasets.get(dataset_id)
        if ds is None:
            raise EvaluationDatasetNotFoundError(dataset_id)
        return ds

    def list_summaries(self) -> list[EvaluationDatasetSummary]:
        return [
            EvaluationDatasetSummary(
                dataset_id=ds.dataset_id,
                version=ds.version,
                capability=ds.capability,
                title=ds.title,
                description=ds.description,
                owner=ds.owner,
                status=ds.status,
                case_count=len(ds.cases),
                created_at=ds.created_at,
            )
            for ds in self._datasets.values()
        ]
