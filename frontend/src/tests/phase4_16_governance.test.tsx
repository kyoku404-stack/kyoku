import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { AgentGovernancePage } from '@/pages/AgentGovernancePage';
import { agentGovernanceService } from '@/services/agentGovernanceService';
import type { GovernanceTargetProfile } from '@/types/agentGovernance';

vi.mock('@/services/agentGovernanceService', () => ({
  agentGovernanceService: {
    listTargets: vi.fn(),
    registerTarget: vi.fn(),
    getTargetProfile: vi.fn(),
    listRequirements: vi.fn(),
    runAssessment: vi.fn(),
    attachEvidence: vi.fn(),
    createRisk: vi.fn(),
    recordDecision: vi.fn(),
    suspendDecision: vi.fn(),
    generateReport: vi.fn(),
  },
}));

const SAMPLE_PROFILE: GovernanceTargetProfile = {
  target: {
    target_id: 'gov_tgt_001',
    tenant_id: 'org_1',
    target_type: 'workflow',
    external_ref_id: 'wf-fin-analysis-01',
    name: 'Autonomous Financial Analysis',
    purpose: 'Summarize quarterly financials.',
    owner_id: 'admin-1',
    intended_users: ['finance'],
    metadata: { autonomy_level: 'autonomous', external_publishing: true },
    activation_status: 'restricted',
  },
  applicable_requirements: [
    {
      requirement_id: 'GOV-REQ-002',
      title: 'Phase 4.13 Quality & Safety Evaluation Baseline',
      description: 'Must pass benchmark.',
      category: 'evaluation',
      severity: 'critical',
      applicable_to: ['workflow'],
      required_evidence_types: ['evaluation'],
      version: 1,
      enabled: true,
    },
  ],
  latest_assessment: {
    assessment_id: 'gov_asm_001',
    tenant_id: 'org_1',
    target_id: 'gov_tgt_001',
    requirement_version: 1,
    status: 'in_progress',
    applicable_requirement_ids: ['GOV-REQ-002'],
    satisfied_requirement_ids: ['GOV-REQ-002'],
    unsatisfied_requirement_ids: [],
    findings: [],
    summary: '1 satisfied',
  },
  latest_decision: {
    decision_id: 'gov_dec_001',
    tenant_id: 'org_1',
    target_type: 'workflow',
    target_id: 'gov_tgt_001',
    status: 'conditionally_approved',
    requirement_version: 1,
    evidence_ids: ['gov_ev_001'],
    reviewer_id: 'admin-1',
    rationale: 'Internal staging only',
    conditions: ['internal_only'],
  },
  risks: [
    {
      risk_id: 'risk_001',
      tenant_id: 'org_1',
      target_type: 'workflow',
      target_id: 'gov_tgt_001',
      title: 'Unsupported financial conclusion',
      description: 'External publish risk',
      likelihood: 4,
      impact: 3,
      inherent_score: 12,
      residual_score: 12,
      severity: 'high',
      status: 'mitigating',
    },
  ],
  evidence: [
    {
      evidence_id: 'gov_ev_001',
      tenant_id: 'org_1',
      target_id: 'gov_tgt_001',
      source_type: 'evaluation',
      source_record_id: 'eval_run_001',
      requirement_id: 'GOV-REQ-002',
      status: 'verified',
      collected_at: '2026-12-07T10:00:00Z',
    },
  ],
};

describe('AgentGovernancePage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(agentGovernanceService.listTargets).mockResolvedValue({
      success: true,
      data: [SAMPLE_PROFILE.target],
    });
    vi.mocked(agentGovernanceService.getTargetProfile).mockResolvedValue({
      success: true,
      data: SAMPLE_PROFILE,
    });
    vi.mocked(agentGovernanceService.generateReport).mockResolvedValue({
      success: true,
      data: {
        report_id: 'gov_rpt_001',
        tenant_id: 'org_1',
        target_id: 'gov_tgt_001',
        target_name: 'Autonomous Financial Analysis',
        target_type: 'workflow',
        activation_status: 'restricted',
        generated_at: '2026-12-07T12:00:00Z',
        requirement_version: 1,
        applicable_requirements: [],
        evidence_references: [SAMPLE_PROFILE.evidence[0] as unknown as Record<string, unknown>],
        risks: [SAMPLE_PROFILE.risks[0] as unknown as Record<string, unknown>],
        decisions: [SAMPLE_PROFILE.latest_decision as unknown as Record<string, unknown>],
        unresolved_gaps: [],
        disclaimer: 'Internal KEEP governance summary report; not an official certification.',
      },
    });
  });

  it('renders governance targets, risks, evidence, and generates report', async () => {
    render(<AgentGovernancePage />);

    await waitFor(() => {
      expect(screen.getByText('Agent Governance, Compliance & Risk')).toBeInTheDocument();
    });

    await waitFor(() => {
      expect(screen.getByText('Autonomous Financial Analysis')).toBeInTheDocument();
      expect(screen.getByText('Unsupported financial conclusion')).toBeInTheDocument();
      expect(screen.getByText(/GOV-REQ-002 · evaluation/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Generate Report' }));

    await waitFor(() => {
      expect(screen.getByText(/Governance Report \(gov_rpt_001\)/)).toBeInTheDocument();
    });
  });
});
