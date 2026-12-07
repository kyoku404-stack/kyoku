# Phase 4.15 — Agent Security, Permissions & Governance Architecture

**Branch:** `agent/ai-lead/feature/phase-4.15-agent-security-permissions-governance`  
**Status:** Active Implementation  
**Specification:** [`devdocs/p4/p4.15.txt`](../../devdocs/p4/p4.15.txt)

---

## 1. Architectural Principle

An LLM or autonomous workflow may **propose** an action, but it can never grant itself permission to perform that action. KEEP enforces centralized, fail-closed, least-privilege authorization across API boundaries, internal services, tool calls, retrieval operations, and workflow resumptions.

- **Trusted Server-Side Identity:** `AgentSecurityContext` (`tenant_id`, `principal_id`, `principal_type`, `execution_id`, `agent_id`, `permissions`, `correlation_id`) is derived strictly from KEEP's verified auth and principal store—never from client headers/payloads or LLM outputs.
- **Central Policy Enforcement Point (PEP):** `AgentPolicyEngine.evaluate(context, request)` enforces tenant matching, identity validity, RBAC + resource ABAC, explicit-deny precedence, and fail-closed defaults.
- **Defense in Depth:** Enforcement wraps Phase 4.6 tool execution, Phase 4.12 approval revalidation, resource access checks, and deterministic threat detection (prompt injection, repeated denials, cross-tenant probing, unknown tool execution).

---

## 2. Module Layout

```
backend/app/agents/security/
├── __init__.py
├── identities.py        # SecurityPrincipalRecord, RoleRecord, PrincipalAssignmentRecord
├── context.py           # AgentSecurityContext, scoped delegation (narrow-only), worker propagation
├── permissions.py       # Explicit action constants & resource scopes
├── roles.py             # Least-privilege default agent/service role definitions
├── policy_models.py     # PolicyRequest, PolicyDecision, SecurityPolicyRecord
├── policy_registry.py   # Versioned policy store & cache invalidation
├── policy_engine.py     # Fail-closed Central Policy Engine (deny-overrides, RBAC+ABAC)
├── resource_access.py   # Resource-level & document classification access guard
├── tenant_isolation.py  # Server-side tenant scope guard
├── approval_guard.py    # Phase 4.12 approval binding & post-approval revalidation guard
├── threat_detection.py  # Deterministic threat rules & security alerts
├── redaction.py         # Secret/token/confidential payload redaction for audit & logs
├── audit.py             # Append-only SecurityAuditService
├── enforcement.py       # PolicyEnforcementPoint (PEP) & execute_authorized_tool
└── repository.py        # BaseAgentSecurityRepository, InMemory & SqlAlchemy repositories
```
