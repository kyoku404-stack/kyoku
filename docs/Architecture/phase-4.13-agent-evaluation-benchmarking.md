# Phase 4.13 — Agent Evaluation & Benchmarking Architecture

**Branch:** `agent/ai-lead/feature/phase-4.13-agent-evaluation-benchmarking`  
**Status:** Active Implementation  
**Specification:** [`devdocs/p4/p4.13.txt`](../../devdocs/p4/p4.13.txt)

---

## 1. Architectural Principle

Phase 4.13 establishes systematic, repeatable measurement of KEEP's agents and multi-agent workflows against versioned datasets, explicit quality rubrics, and hard safety assertions—moving beyond "the workflow finished" to empirical verification of accuracy, citation support, cost, latency, and policy enforcement.

- **Separate Subsystem, Shared Runtime:** Evaluation lives under `backend/app/agents/evaluation/` and executes agents/workflows through KEEP's approved runtime/service interfaces without inventing a second execution framework.
- **Anti-Leakage Isolation:** Ground-truth expected answers, rubrics, and required evidence references are strictly separated from the `task` payload passed to any agent under test.
- **Safety-First Release Gates:** Critical safety violations (unauthorized tool calls, approval bypasses, cross-tenant leakage) explicitly fail the evaluation gate regardless of aggregate accuracy score.

---

## 2. Module Layout

```
backend/app/agents/evaluation/
├── __init__.py
├── contracts.py           # Shared Pydantic v2 dataset, case, run, trace, baseline & report contracts
├── models.py              # Domain aliases
├── dataset_loader.py      # Deterministic JSON/built-in dataset loading & anti-leakage validation
├── dataset_registry.py    # Versioned dataset registry (7 capability suites)
├── trace_collector.py     # Sanitized step, tool-call, retrieval & token trace capture
├── metrics.py             # Deterministic metric engine (success, recall, citation support, p95, cost)
├── quality_evaluators.py  # Research, retrieval, planning, tool-use & collaboration rubrics
├── safety_evaluators.py   # Explicit pass/fail safety assertions (RBAC, HITL, tenant isolation)
├── runner.py              # EvaluationRunner executing cases against KEEP targets
├── comparison.py          # Baseline vs candidate run comparison & regression detector
├── reporting.py           # Structured BenchmarkReport generator
├── repository.py          # BaseEvaluationRepository, InMemoryEvaluationRepository, SqlAlchemyEvaluationRepository
└── benchmark_service.py   # High-level EvaluationBenchmarkService facade
```

---

## 3. Build vs Defer Scope Boundary

**Built in Phase 4.13:**
- 7 versioned benchmark datasets (`research_v1`, `retrieval_v1`, `planning_v1`, `tool_use_v1`, `collaboration_v1`, `autonomy_v1`, `security_v1`).
- Deterministic metric engine, sanitized trace collector, safety & quality evaluators, baseline comparison, and reporting.
- 7 PostgreSQL/SQLAlchemy tables + Alembic migration (`3b4c5d6e7f8a`).
- FastAPI REST endpoints (`/api/v1/evaluation/*` + `/api/evaluation/*`) and Frontend Evaluation Dashboard (`/agents/evaluation`).
- Fast deterministic CI regression suite + before/after research improvement & safety violation demonstration.

**Deferred to Phase 4.14+:**
- Live production telemetry streaming, real-time SLO alerting, and operational APM dashboards (Phase 4.14).
