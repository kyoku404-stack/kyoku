"""KEEP Phase 4.15 — Explicit Agent Action Permissions."""

from __future__ import annotations

KNOWLEDGE_READ = "knowledge.read"
KNOWLEDGE_SEARCH = "knowledge.search"
RESEARCH_EXECUTE = "research.execute"
RESEARCH_FINDINGS_READ = "research.findings.read"
MEMORY_READ = "memory.read"
MEMORY_WRITE = "memory.write"
REPORT_CREATE_DRAFT = "report.create_draft"
REPORT_PUBLISH = "report.publish"
TOOL_EXECUTE = "tool.execute"
INTELLIGENCE_SCAN = "intelligence.scan"
INSIGHT_CREATE_CANDIDATE = "insight.create_candidate"
WORKFLOW_EXECUTE = "workflow.execute"
WORKFLOW_CANCEL = "workflow.cancel"
SECURITY_POLICY_MANAGE = "security.policy.manage"
SECURITY_AUDIT_READ = "security.audit.read"

ALL_AGENT_PERMISSIONS: frozenset[str] = frozenset(
    {
        KNOWLEDGE_READ,
        KNOWLEDGE_SEARCH,
        RESEARCH_EXECUTE,
        RESEARCH_FINDINGS_READ,
        MEMORY_READ,
        MEMORY_WRITE,
        REPORT_CREATE_DRAFT,
        REPORT_PUBLISH,
        TOOL_EXECUTE,
        INTELLIGENCE_SCAN,
        INSIGHT_CREATE_CANDIDATE,
        WORKFLOW_EXECUTE,
        WORKFLOW_CANCEL,
        SECURITY_POLICY_MANAGE,
        SECURITY_AUDIT_READ,
    }
)
