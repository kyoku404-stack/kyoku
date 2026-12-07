# Phase 4.17 — Agent Incident Management & Recovery Architecture

## Overview
Phase 4.17 makes KEEP resilient to operational failures involving AI agents, workflows, tools, knowledge connectors, security controls, and external integrations. It provides structured incident detection, deduplication, correlation, policy-controlled containment, idempotent recovery, verification, and post-incident review.

## Architectural Rule
Incident management **coordinates** response; it does NOT replace Phase 4.2/4.3/4.9 runtime/workflow state, Phase 4.12 human approvals, Phase 4.14 observability, Phase 4.15 security enforcement, or Phase 4.16 governance. Every containment and recovery action must execute through allowlisted handlers with explicit authorization, idempotency keys, and preconditions.

## Lifecycle & State Machine
`open → investigating → contained → recovering → monitoring → resolved → closed`
- Resolution requires configured recovery verification (`incident_verifications`) and must not auto-close merely because a retry succeeded.
- Failed containment (e.g., failed cancellation) records an unsuccessful attempt and does NOT transition the incident to `contained`.

## Modules
- `backend/app/agents/incidents/` (alias `backend/app/incidents/`): incident contracts, lifecycle transitions, severity scoring, deduplication fingerprints, correlation, ownership, and persistence.
- `backend/app/agents/incident_detection/` (alias `backend/app/incident_detection/`): signal ingestion, configurable rules, and adapters for Phase 4.14 observability, Phase 4.15 security, and Phase 4.13 evaluation.
- `backend/app/agents/recovery/` (alias `backend/app/recovery/`): bounded `ResponseAction` registry, authorization/approval checks, idempotent external side-effect guards, containment, recovery verification, and postmortem reports.
