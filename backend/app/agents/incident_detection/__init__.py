"""Phase 4.17 Incident Detection & Correlation package."""

from backend.app.agents.incident_detection.contracts import (
    DetectionDecision,
    DetectionRule,
    IncidentSignal,
)
from backend.app.agents.incident_detection.evaluation_adapter import (
    signal_from_evaluation_regression,
)
from backend.app.agents.incident_detection.observability_adapter import (
    signal_from_observability_alert,
)
from backend.app.agents.incident_detection.rules import (
    DEFAULT_DETECTION_RULES,
    evaluate_signal,
)
from backend.app.agents.incident_detection.security_adapter import (
    signal_from_security_alert,
)
from backend.app.agents.incident_detection.signal_ingestion import (
    ALLOWED_SIGNAL_SOURCES,
    sanitize_signal_details,
    validate_signal,
)

__all__ = [
    "ALLOWED_SIGNAL_SOURCES",
    "DEFAULT_DETECTION_RULES",
    "DetectionDecision",
    "DetectionRule",
    "IncidentSignal",
    "evaluate_signal",
    "sanitize_signal_details",
    "signal_from_evaluation_regression",
    "signal_from_observability_alert",
    "signal_from_security_alert",
    "validate_signal",
]
