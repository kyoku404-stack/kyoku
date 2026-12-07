"""Configurable incident detection rules for Phase 4.17."""

from __future__ import annotations

from backend.app.agents.incident_detection.contracts import (
    DetectionDecision,
    DetectionRule,
    IncidentSignal,
)
from backend.app.agents.incidents.severity import classify_incident_severity

DEFAULT_DETECTION_RULES: tuple[DetectionRule, ...] = (
    DetectionRule(
        rule_id="DET-SEC-001",
        source="security",
        signal_type_pattern="cross_tenant",
        category="security",
        default_severity="critical",
        auto_contain_action="pause_workflow",
    ),
    DetectionRule(
        rule_id="DET-SEC-002",
        source="security",
        signal_type_pattern="forbidden_tool",
        category="security",
        default_severity="high",
        auto_contain_action="disable_tool",
    ),
    DetectionRule(
        rule_id="DET-OBS-001",
        source="observability",
        signal_type_pattern="connector",
        category="dependency",
        default_severity="high",
        auto_contain_action="quarantine_connector",
    ),
    DetectionRule(
        rule_id="DET-OBS-002",
        source="observability",
        signal_type_pattern="timeout",
        category="availability",
        default_severity="medium",
        auto_contain_action="pause_workflow",
    ),
    DetectionRule(
        rule_id="DET-EVAL-001",
        source="evaluation",
        signal_type_pattern="regression",
        category="quality",
        default_severity="high",
        auto_contain_action="pause_workflow",
    ),
)


def evaluate_signal(
    signal: IncidentSignal,
    rules: tuple[DetectionRule, ...] = DEFAULT_DETECTION_RULES,
) -> DetectionDecision:
    """Evaluate a validated signal against detection rules without trusting raw command strings."""
    sig_lower = signal.signal_type.lower()
    src_lower = signal.source.lower()
    for rule in rules:
        if not rule.enabled:
            continue
        if rule.source == src_lower and rule.signal_type_pattern in sig_lower:
            severity = classify_incident_severity(
                signal_type=signal.signal_type,
                details=signal.details,
                requested_severity=rule.default_severity,
            )
            return DetectionDecision(
                should_create_incident=True,
                category=rule.category,
                severity=severity,
                title=f"[{rule.category.upper()}] {signal.signal_type} on {signal.resource_type}:{signal.resource_id}",
                description=f"Signal {signal.signal_id} from {signal.source} matched rule {rule.rule_id}.",
                recommended_containment=rule.auto_contain_action,
            )

    severity = classify_incident_severity(
        signal_type=signal.signal_type,
        details=signal.details,
    )
    return DetectionDecision(
        should_create_incident=True,
        category="operational",
        severity=severity,
        title=f"{signal.signal_type} on {signal.resource_type}:{signal.resource_id}",
        description=f"Signal {signal.signal_id} received from {signal.source}.",
        recommended_containment=None,
    )
