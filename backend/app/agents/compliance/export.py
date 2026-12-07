"""Audit export helpers for governance reports."""

from __future__ import annotations

import json
from dataclasses import asdict

from backend.app.agents.compliance.contracts import GovernanceReport


def export_report_json(report: GovernanceReport) -> str:
    """Serialize a GovernanceReport to deterministic indented JSON."""
    return json.dumps(asdict(report), indent=2, sort_keys=True)
