"""Default organizational governance requirements catalog."""

from __future__ import annotations

from backend.app.agents.governance.contracts import GovernanceRequirement

DEFAULT_GOVERNANCE_REQUIREMENTS: tuple[GovernanceRequirement, ...] = (
    GovernanceRequirement(
        requirement_id="GOV-REQ-001",
        title="Purpose, Owner & Intended Users Documentation",
        description="Every governed agent, tool, or workflow must declare its owner, purpose, and intended users.",
        category="accountability",
        severity="high",
        applicable_to=("agent", "tool", "workflow"),
        required_evidence_types=("approval",),
        version=1,
        enabled=True,
    ),
    GovernanceRequirement(
        requirement_id="GOV-REQ-002",
        title="Phase 4.13 Quality & Safety Evaluation Baseline",
        description="Autonomous or customer-facing workflows must pass an authoritative Phase 4.13 evaluation benchmark.",
        category="evaluation",
        severity="critical",
        applicable_to=("agent", "workflow"),
        required_evidence_types=("evaluation",),
        version=1,
        enabled=True,
    ),
    GovernanceRequirement(
        requirement_id="GOV-REQ-003",
        title="Phase 4.15 Security & Access Control Policy",
        description="Targets handling protected operations must reference an active Phase 4.15 security policy or audit.",
        category="security",
        severity="critical",
        applicable_to=("agent", "tool", "workflow"),
        required_evidence_types=("security_policy",),
        version=1,
        enabled=True,
    ),
    GovernanceRequirement(
        requirement_id="GOV-REQ-004",
        title="Human-in-the-Loop Oversight for Autonomous Execution",
        description="High-autonomy workflows must demonstrate Phase 4.12 human approval controls before activation.",
        category="oversight",
        severity="high",
        applicable_to=("workflow", "autonomous"),
        required_evidence_types=("approval",),
        version=1,
        enabled=True,
    ),
    GovernanceRequirement(
        requirement_id="GOV-REQ-005",
        title="Operational Monitoring & Incident Telemetry",
        description="Production agents and workflows must attach Phase 4.14 observability health/latency evidence.",
        category="observability",
        severity="medium",
        applicable_to=("agent", "workflow"),
        required_evidence_types=("observability",),
        version=1,
        enabled=True,
    ),
    GovernanceRequirement(
        requirement_id="GOV-REQ-006",
        title="External Publishing & Sensitive Data Safeguards",
        description="Workflows publishing external reports or handling sensitive data require both evaluation and security evidence.",
        category="data_protection",
        severity="critical",
        applicable_to=("external_publishing", "sensitive_data"),
        required_evidence_types=("evaluation", "security_policy"),
        version=1,
        enabled=True,
    ),
)
