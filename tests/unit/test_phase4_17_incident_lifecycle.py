"""Unit tests for Phase 4.17 Member 1: Incident contracts, lifecycle, deduplication & severity."""

from __future__ import annotations

import pytest

from backend.app.agents.errors import IncidentInvalidTransitionError
from backend.app.agents.incidents import (
    Incident,
    classify_incident_severity,
    compute_dedup_fingerprint,
    matches_correlation,
    validate_incident_transition,
)


def test_severity_classification_handles_cross_tenant_and_connector_outage() -> None:
    assert (
        classify_incident_severity(
            signal_type="cross_tenant_probe",
            details={"cross_tenant_suspected": True},
        )
        == "critical"
    )
    assert (
        classify_incident_severity(
            signal_type="connector_down",
            details={"critical_workflow": True},
        )
        == "high"
    )
    assert classify_incident_severity(signal_type="repeated_timeout") == "medium"
    assert classify_incident_severity(signal_type="single_agent_error") == "low"


def test_lifecycle_transitions_enforce_state_machine() -> None:
    validate_incident_transition("open", "contained")
    validate_incident_transition("contained", "recovering")
    validate_incident_transition("recovering", "monitoring")
    validate_incident_transition("monitoring", "resolved")
    validate_incident_transition("resolved", "closed")

    with pytest.raises(IncidentInvalidTransitionError):
        validate_incident_transition("closed", "open")


def test_deduplication_fingerprint_isolates_tenants_and_resources() -> None:
    fp_a1 = compute_dedup_fingerprint(
        tenant_id="tenant-a",
        source="observability",
        signal_type="connector_down",
        resource_type="connector",
        resource_id="conn-rag-1",
    )
    fp_a2 = compute_dedup_fingerprint(
        tenant_id="tenant-a",
        source="observability",
        signal_type="connector_down",
        resource_type="connector",
        resource_id="conn-rag-2",
    )
    fp_b1 = compute_dedup_fingerprint(
        tenant_id="tenant-b",
        source="observability",
        signal_type="connector_down",
        resource_type="connector",
        resource_id="conn-rag-1",
    )
    assert fp_a1 != fp_a2
    assert fp_a1 != fp_b1

    inc = Incident(
        incident_id="inc_1",
        tenant_id="tenant-a",
        title="Connector error",
        description="Outdated/erroring",
        severity="high",
        status="open",
        source_type="observability",
        source_id="alert_1",
        owner_id=None,
        fingerprint=fp_a1,
        correlation_id="corr-123",
    )
    assert matches_correlation(inc, tenant_id="tenant-a", fingerprint=fp_a1, correlation_id=None)
    assert not matches_correlation(inc, tenant_id="tenant-b", fingerprint=fp_a1, correlation_id=None)
