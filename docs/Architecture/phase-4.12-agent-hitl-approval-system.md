# Phase 4.12 — Human-in-the-Loop (HITL) & Approval System Architecture

**Branch:** `agent/ai-lead/feature/phase-4.12-agent-hitl-approval-system`  
**Status:** Active Implementation  
**Specification:** [`devdocs/p4/p4.12.txt`](../../devdocs/p4/p4.12.txt)

---

## 1. Architectural Principle

AI agents and autonomous workflows can **recommend** an action, but KEEP's **Approval & Policy Services** decide whether that action may proceed.

- **KEEP Owns Authoritative Approval State:** LangGraph can pause and resume orchestration, but the authoritative approval status, quorum decisions, action digest, and audit history live in KEEP's persistent PostgreSQL/SQLAlchemy database (`approval_requests`, `approval_decisions`, `approval_audit_events`, `approval_notifications`, `approval_execution_links`). A graph checkpoint alone is never an approval record or an authorization decision.
- **Zero-Trust Context:** `tenant_id`, `requester_id`, `approver_id`, and `roles` always originate from KEEP's verified backend auth dependency (`AuthenticatedUser`), never from client payloads or LLM outputs.
- **Action Digest Integrity:** Every approval request binds a deterministic SHA-256 `action_digest` computed over canonicalized `(action_type, action_arguments, target_resource_ref, action_version)`. Any mutation to arguments or target invalidates the approval prior to execution.

---

## 2. Layered Module Architecture

```
backend/app/agents/approvals/
├── __init__.py          # Public package exports
├── enums.py             # ApprovalStatus, DecisionType, RiskLevel, AuditAction, NotificationStatus
├── contracts.py         # Pydantic v2 contracts, ApprovalSecurityContext, metrics & ID generators
├── action_digest.py     # Canonical SHA-256 digest computation, verification & sensitive payload masking
├── transitions.py       # Explicit finite state machine validation
├── policy.py            # Deterministic ApprovalPolicyEngine (risk, SoD, roles, quorum, expiry, policy version)
├── audit.py             # Append-only ApprovalAuditLogger
├── notifications.py     # ApprovalNotificationDispatcher (durable outbox/DB records)
├── repository.py        # BaseApprovalRepository, InMemoryApprovalRepository, SqlAlchemyApprovalRepository
└── service.py           # ApprovalService (create, decide, cancel, expire, claim/complete execution, reconcile)
```

Compatibility aliases are exposed at `backend/app/approvals/` and integration gates are mounted at:
- `backend/app/agents/workflows/approval_gate.py` (Workflow & LangGraph durable pause/resume gate)
- `backend/app/agents/tools/execution_gate.py` (Pre-execution revalidation & idempotent claim gate for Phase 4.6)

---

## 3. Lifecycle State Machine

Valid states: `pending`, `approved`, `rejected`, `expired`, `cancelled`, `executing`, `executed`, `failed`, `invalidated`.

- `pending` -> `approved` | `rejected` | `expired` | `cancelled` | `invalidated`
- `approved` -> `executing` | `expired` | `cancelled` | `invalidated`
- `executing` -> `executed` | `failed` | `invalidated`
- Terminal states (`rejected`, `expired`, `cancelled`, `executed`, `failed`, `invalidated`): immutable; a revised action requires a new approval request.

---

## 4. Build vs Defer Scope Boundary

**Built in Phase 4.12:**
- Durable approval requests, quorum decisions, append-only audit trail, notification outbox records, and execution links.
- Deterministic policy engine (risk classification, self-approval/SoD checks, role checks, expiry, policy-version invalidation).
- Cryptographic canonical action-digest verification & sensitive payload redaction.
- Workflow pause/resume gate (`approval_gate`) & Phase 4.6 execution gate (`execution_gate`) with idempotent execution claims and reconciliation for uncertain external outcomes.
- FastAPI REST endpoints (`/api/v1/approvals/*` + `/api/approvals/*`) & Frontend Approval Inbox UI (`/agents/approvals`).

**Deferred to Phase 4.13+:**
- Automated benchmark evaluation suites (4.13), Prometheus/OpenTelemetry external SLO dashboards (4.14), and enterprise SSO/IdP policy federation (4.15+).
