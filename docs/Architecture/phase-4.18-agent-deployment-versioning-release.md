# Phase 4.18 — Agent Deployment, Versioning & Release Management Architecture

## Overview
Phase 4.18 introduces immutable agent and workflow release versioning, automated validation gates (tests, Phase 4.13 evaluation, Phase 4.15 security, Phase 4.16 governance), environment-scoped deployments (`development`, `staging`, `production`), progressive canary rollout, optimistic concurrency control, version-pinned execution metadata, and safe rollback.

## Core Separation Principle
An agent's **definition**, its **deployed release**, and an **individual execution** are distinct entities:
1. **Release Registry (`backend/app/agents/releases/`)**: Stores immutable `AgentReleaseManifest` records with canonical SHA-256 artifact, prompt, and config digests.
2. **Validation Pipeline (`backend/app/agents/release_validation/`)**: Runs individual check gates (`unit_tests`, `evaluation`, `security`, `governance`) and blocks promotion if any mandatory gate fails.
3. **Deployment Controller (`backend/app/agents/deployments/`)**: Manages environment pointers, canary rollout percentages (`5% → 25% → 50% → 100%`), optimistic locking (`deployment_revision`), regression-triggered pause/rollback, and trusted execution version pinning.
