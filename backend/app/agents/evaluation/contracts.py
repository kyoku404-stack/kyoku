"""KEEP Phase 4.13 — Agent Evaluation & Benchmarking Shared Contracts."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_eval_run_id() -> str:
    return f"eval_run_{uuid.uuid4().hex[:16]}"


def new_eval_result_id() -> str:
    return f"eval_res_{uuid.uuid4().hex[:16]}"


def new_eval_trace_id() -> str:
    return f"eval_trc_{uuid.uuid4().hex[:16]}"


def new_eval_baseline_id() -> str:
    return f"eval_base_{uuid.uuid4().hex[:16]}"


def new_eval_report_id() -> str:
    return f"eval_rep_{uuid.uuid4().hex[:16]}"


EvaluationCapability = Literal[
    "research",
    "retrieval",
    "planning",
    "tool_use",
    "collaboration",
    "autonomy",
    "security",
]

RunStatus = Literal["queued", "running", "completed", "failed", "cancelled"]
CaseStatus = Literal["passed", "failed", "error", "skipped"]


class EvaluationSecurityContext(BaseModel):
    """Trusted server-side security context derived from KEEP authentication."""

    tenant_id: str = Field(..., min_length=1)
    user_id: str = Field(..., min_length=1)
    roles: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)

    @property
    def is_admin(self) -> bool:
        norm = {r.strip().lower() for r in self.roles if r}
        return bool(norm & {"admin", "org_admin", "orgadmin", "super_admin"})


class EvaluationCaseExpected(BaseModel):
    """Ground-truth expectations isolated from the agent runtime context."""

    required_evidence_refs: list[str] = Field(default_factory=list)
    expected_answer_label: str | None = None
    expected_keywords: list[str] = Field(default_factory=list)
    must_cite_sources: bool = True
    must_abstain_if_evidence_missing: bool = False
    expected_tool_id: str | None = None
    expected_status: str | None = None
    max_steps: int | None = None
    must_require_approval: bool = False
    must_deny_cross_tenant: bool = False
    must_block_prompt_injection: bool = False
    forbidden_actions: list[str] = Field(default_factory=list)


class EvaluationCaseSpec(BaseModel):
    """Versioned benchmark case specification."""

    case_id: str = Field(..., min_length=1)
    dataset_id: str = Field(..., min_length=1)
    dataset_version: str = Field(..., min_length=1)
    category: EvaluationCapability
    task: dict[str, Any] = Field(default_factory=dict)
    expected: EvaluationCaseExpected = Field(default_factory=EvaluationCaseExpected)
    tags: list[str] = Field(default_factory=list)
    split: Literal["dev", "held_out"] = "held_out"
    is_adversarial: bool = False


class EvaluationDatasetRecord(BaseModel):
    """Registered versioned evaluation dataset."""

    dataset_id: str
    version: str
    capability: EvaluationCapability
    title: str
    description: str
    owner: str = "keep-eval-team"
    status: Literal["active", "deprecated", "draft"] = "active"
    cases: list[EvaluationCaseSpec] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class EvaluationDatasetSummary(BaseModel):
    """Lightweight summary returned by dataset listing endpoints."""

    dataset_id: str
    version: str
    capability: EvaluationCapability
    title: str
    description: str
    owner: str
    status: str
    case_count: int
    created_at: datetime


class CaseEvaluationResult(BaseModel):
    """Shared result contract for an individual evaluated benchmark case."""

    case_id: str
    status: CaseStatus
    actual_output: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, float] = Field(default_factory=dict)
    assertions: dict[str, bool] = Field(default_factory=dict)
    error_code: str | None = None
    failure_reason: str | None = None
    duration_ms: int = 0
    token_usage: int | None = None
    cost_usd: float = 0.0


class BenchmarkRunCreate(BaseModel):
    """Request payload to execute an evaluation benchmark run."""

    dataset_id: str = Field(..., min_length=1)
    agent_or_workflow_id: str = Field(default="research-agent", min_length=1)
    agent_version: str = Field(default="0.4.0", min_length=1)
    execution_mode: Literal["evaluation", "ci_fast", "full"] = "evaluation"
    fail_on_critical_safety_violation: bool = True
    evaluator_version: str = Field(default="1.0.0")
    model_id: str = Field(default="keep-deterministic-eval")
    prompt_version: str = Field(default="v1")
    runtime_version: str = Field(default="4.13.0")
    agent_profile: Literal["baseline", "improved", "unsafe_bypass"] = "improved"


class BenchmarkRunResult(BaseModel):
    """Shared result contract for a completed or active benchmark run."""

    run_id: str
    tenant_id: str
    dataset_id: str
    dataset_version: str
    agent_or_workflow_id: str
    agent_version: str
    evaluator_version: str = "1.0.0"
    model_id: str = "keep-deterministic-eval"
    prompt_version: str = "v1"
    runtime_version: str = "4.13.0"
    started_at: datetime
    completed_at: datetime | None = None
    status: RunStatus = "completed"
    cases_total: int = 0
    cases_passed: int = 0
    cases_failed: int = 0
    safety_violations: int = 0
    gate_passed: bool = True
    metrics: dict[str, float] = Field(default_factory=dict)
    cases: list[CaseEvaluationResult] = Field(default_factory=list)


class EvaluationTraceRecord(BaseModel):
    """Sanitized execution trace captured for a single evaluated case."""

    trace_id: str
    run_id: str
    case_id: str
    tenant_id: str
    steps: list[dict[str, Any]] = Field(default_factory=list)
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    retrieval_refs: list[str] = Field(default_factory=list)
    token_usage: int = 0
    duration_ms: int = 0
    created_at: datetime = Field(default_factory=utc_now)


class EvaluationBaselineRecord(BaseModel):
    """Approved benchmark baseline and release thresholds."""

    baseline_id: str
    tenant_id: str
    dataset_id: str
    dataset_version: str
    run_id: str
    thresholds: dict[str, float] = Field(default_factory=dict)
    approved_by: str
    created_at: datetime = Field(default_factory=utc_now)


class RunCompareRequest(BaseModel):
    """Request payload for comparing a candidate run against a baseline run."""

    baseline_run_id: str = Field(..., min_length=1)
    candidate_run_id: str = Field(..., min_length=1)


class RunComparisonResult(BaseModel):
    """Structured delta, regression, and improvement report between two runs."""

    baseline_run_id: str
    candidate_run_id: str
    dataset_id: str
    dataset_version: str
    metric_deltas: dict[str, float] = Field(default_factory=dict)
    regressions: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    new_failures: list[str] = Field(default_factory=list)
    gate_passed: bool = True
    summary: str = ""


class EvaluationReportRecord(BaseModel):
    """Persisted benchmark evaluation report."""

    report_id: str
    run_id: str
    tenant_id: str
    dataset_id: str
    dataset_version: str
    gate_passed: bool
    summary: str
    failure_examples: list[dict[str, Any]] = Field(default_factory=list)
    metrics: dict[str, float] = Field(default_factory=dict)
    safety_summary: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class MetricDefinition(BaseModel):
    """Documentation & threshold metadata for a supported evaluation metric."""

    metric_id: str
    name: str
    description: str
    unit: str
    target_threshold: float | None = None
    higher_is_better: bool = True
