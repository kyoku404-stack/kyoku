# Phase 4.16 — Agent Governance, Compliance & Risk Management Architecture

## Overview
Phase 4.16 builds an auditable, measurable, and reviewable AI governance lifecycle on top of KEEP's existing agent runtime, autonomous workflows, approvals (Phase 4.12), evaluations (Phase 4.13), observability (Phase 4.14), and security/permissions (Phase 4.15).

## Architectural Boundary
- **Governance Engine (`backend/app/agents/governance/`)** evaluates organizational readiness, requirement satisfaction, review schedules, and deployment status (`approved`, `conditionally_approved`, `rejected`, `suspended`, `expired`).
- **Risk Register (`backend/app/agents/risk/`)** tracks inherent and residual risk (`Likelihood * Impact`, 1–25), owners, mitigations, acceptances, and overdue reviews.
- **Compliance Evidence (`backend/app/agents/compliance/`)** collects and validates non-sensitive references to existing KEEP records (Phase 4.13 evaluations, Phase 4.15 security policies/audits, Phase 4.12 approvals, Phase 4.14 observability) with tenant verification, freshness checks, and permission checks.
- **Separation from Runtime Security:** Governance does NOT replace Phase 4.15's `AgentPolicyEngine`. Governance governs deployment/activation readiness and conditions; Phase 4.15 continues to enforce runtime RBAC/ABAC on every protected action.

## Lifecycle Flow
1. Register target (`agent`, `tool`, or `workflow`) with owner, purpose, and metadata (`autonomy_level`, `sensitive_data`, `external_publishing`).
2. Calculate applicable versioned governance requirements and initial risk profile.
3. Collect and validate evidence references from KEEP subsystems.
4. Assess gaps/findings and unresolved risks.
5. Record human governance decision (`approved`, `conditionally_approved`, `rejected`, `suspended`) with rationale, reviewer identity, requirement version snapshot, and conditions.
6. Enforce governance status at workflow/agent activation boundaries via `GovernanceActivationGuard`.
7. Generate traceable compliance reports with requirement versions, evidence references, risks, and unresolved gaps.
