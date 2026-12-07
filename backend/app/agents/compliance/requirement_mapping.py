"""Map compliance evidence to applicable governance requirements."""

from __future__ import annotations

from collections.abc import Iterable

from backend.app.agents.compliance.contracts import EvidenceReference
from backend.app.agents.governance.contracts import GovernanceRequirement


def map_evidence_to_requirements(
    requirements: Iterable[GovernanceRequirement],
    evidence_items: Iterable[EvidenceReference],
) -> tuple[list[str], list[str], list[dict[str, str]]]:
    """Return (satisfied_ids, unsatisfied_ids, findings) from verified evidence.

    Missing evidence is explicitly marked as status='unknown' (not_demonstrated),
    never silently treated as passing.
    """
    verified_by_req: dict[str, set[str]] = {}
    for ev in evidence_items:
        if ev.status == "verified":
            verified_by_req.setdefault(ev.requirement_id, set()).add(ev.source_type)

    satisfied: list[str] = []
    unsatisfied: list[str] = []
    findings: list[dict[str, str]] = []

    for req in requirements:
        present_types = verified_by_req.get(req.requirement_id, set())
        required_types = set(req.required_evidence_types)
        if required_types.issubset(present_types) and present_types:
            satisfied.append(req.requirement_id)
        else:
            unsatisfied.append(req.requirement_id)
            missing_types = sorted(required_types - present_types)
            findings.append(
                {
                    "requirement_id": req.requirement_id,
                    "severity": req.severity,
                    "status": "unknown",
                    "title": f"Not demonstrated: {req.title}",
                    "details": (
                        "Missing verified compliance evidence for source types: "
                        + (", ".join(missing_types) if missing_types else "any")
                    ),
                }
            )

    return satisfied, unsatisfied, findings
