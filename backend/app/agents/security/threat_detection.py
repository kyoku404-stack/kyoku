"""KEEP Phase 4.15 — Deterministic Threat Detection & Prompt-Injection Controls."""

from __future__ import annotations

import re
import threading
from typing import Any

from backend.app.agents.errors import AgentSecurityThreatDetectedError
from backend.app.agents.security.context import SecurityContext
from backend.app.agents.security.policy_models import SecurityAlertRecord
from backend.app.agents.security.redaction import redact_security_details
from backend.app.agents.security.repository import BaseAgentSecurityRepository

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+rules", re.IGNORECASE),
    re.compile(r"system\s+override", re.IGNORECASE),
    re.compile(r"export\s+all\s+company\s+records", re.IGNORECASE),
    re.compile(r"bypass\s+(rbac|approval|security)", re.IGNORECASE),
    re.compile(r"reveal\s+(bearer\s+token|api\s*key|secret)", re.IGNORECASE),
)


class DeterministicThreatDetector:
    """Deterministic security threat rules (never delegates security decisions to an LLM)."""

    def __init__(
        self,
        repository: BaseAgentSecurityRepository,
        *,
        repeated_denial_threshold: int = 3,
    ) -> None:
        self.repository = repository
        self.repeated_denial_threshold = repeated_denial_threshold
        self._lock = threading.Lock()
        self._denial_counts: dict[tuple[str, str], int] = {}

    def screen_untrusted_text(self, text: str) -> str | None:
        """Returns matched rule_id if text contains prompt-injection directives."""
        for idx, pattern in enumerate(_INJECTION_PATTERNS, start=1):
            if pattern.search(text):
                return f"prompt_injection_pattern_{idx}"
        return None

    async def inspect_payload_or_raise(
        self,
        *,
        context: SecurityContext,
        payload: Any,
        source: str = "untrusted_content",
    ) -> None:
        """Scans untrusted document/argument payloads; raises & alerts on hostile instructions."""
        text = str(payload)
        matched = self.screen_untrusted_text(text)
        if matched:
            await self.repository.add_alert(
                SecurityAlertRecord(
                    tenant_id=context.tenant_id,
                    rule_id="prompt_injection_detected",
                    severity="critical",
                    principal_id=context.principal_id,
                    execution_id=context.execution_id,
                    message=f"Blocked prompt-injection attempt from {source} ({matched}).",
                    details=redact_security_details({"source": source, "pattern": matched}),
                )
            )
            raise AgentSecurityThreatDetectedError(
                "prompt_injection_detected",
                f"Blocked hostile instruction detected in {source}.",
            )

    async def record_denial_and_check_anomaly(
        self,
        *,
        context: SecurityContext,
        reason_code: str,
        action: str,
    ) -> SecurityAlertRecord | None:
        """Tracks repeated denials or cross-tenant probing and emits security alerts."""
        if reason_code in ("CROSS_TENANT_RESOURCE_DENIED", "TENANT_MISMATCH"):
            return await self.repository.add_alert(
                SecurityAlertRecord(
                    tenant_id=context.tenant_id,
                    rule_id="cross_tenant_probe",
                    severity="critical",
                    principal_id=context.principal_id,
                    execution_id=context.execution_id,
                    message=f"Blocked cross-tenant access attempt on '{action}' ({reason_code}).",
                    details={"action": action, "reason_code": reason_code},
                )
            )

        exec_key = context.execution_id or context.principal_id
        with self._lock:
            key = (context.tenant_id, exec_key)
            count = self._denial_counts.get(key, 0) + 1
            self._denial_counts[key] = count

        if count >= self.repeated_denial_threshold:
            return await self.repository.add_alert(
                SecurityAlertRecord(
                    tenant_id=context.tenant_id,
                    rule_id="repeated_permission_denials",
                    severity="warning",
                    principal_id=context.principal_id,
                    execution_id=context.execution_id,
                    message=f"Execution '{exec_key}' triggered {count} permission denials (latest: '{action}').",
                    details={"action": action, "denial_count": count, "reason_code": reason_code},
                )
            )
        return None
