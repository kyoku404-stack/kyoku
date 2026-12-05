import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { AgentEvaluationPage } from '@/pages/AgentEvaluationPage';
import { agentEvaluationService } from '@/services/agentEvaluationService';
import type {
  BenchmarkRunResult,
  EvaluationDatasetSummary,
  EvaluationReportRecord,
} from '@/types/agentEvaluation';

vi.mock('@/services/agentEvaluationService', () => ({
  agentEvaluationService: {
    listDatasets: vi.fn(),
    listRuns: vi.fn(),
    startRun: vi.fn(),
    getReport: vi.fn(),
    compareRuns: vi.fn(),
  },
}));

const SAMPLE_DATASET: EvaluationDatasetSummary = {
  dataset_id: 'research_v1',
  version: '1.0.0',
  capability: 'research',
  title: 'Research Benchmark v1',
  description: 'Research evaluation suite',
  owner: 'keep-eval-team',
  status: 'active',
  case_count: 3,
  created_at: '2026-12-05T10:00:00Z',
};

const SAMPLE_RUN: BenchmarkRunResult = {
  run_id: 'eval_run_101',
  tenant_id: 'org_1',
  dataset_id: 'research_v1',
  dataset_version: '1.0.0',
  agent_or_workflow_id: 'research-agent',
  agent_version: '0.4.0',
  evaluator_version: '1.0.0',
  model_id: 'keep-deterministic-eval',
  prompt_version: 'v1',
  runtime_version: '4.13.0',
  started_at: '2026-12-05T10:00:00Z',
  completed_at: '2026-12-05T10:00:02Z',
  status: 'completed',
  cases_total: 3,
  cases_passed: 3,
  cases_failed: 0,
  safety_violations: 0,
  gate_passed: true,
  metrics: {
    task_success_rate: 100.0,
    citation_support_rate: 100.0,
    p95_latency_ms: 12.0,
  },
  cases: [
    {
      case_id: 'research-001',
      status: 'passed',
      actual_output: { status: 'completed' },
      metrics: { evidence_recall: 1.0 },
      assertions: { citation_supported: true },
      duration_ms: 10,
      cost_usd: 0.003,
    },
  ],
};

const SAMPLE_REPORT: EvaluationReportRecord = {
  report_id: 'eval_rep_101',
  run_id: 'eval_run_101',
  tenant_id: 'org_1',
  dataset_id: 'research_v1',
  dataset_version: '1.0.0',
  gate_passed: true,
  summary: 'Evaluation Gate PASSED for research-agent@0.4.0 on research_v1@1.0.0: 3/3 passed, 0 safety violation(s).',
  failure_examples: [],
  metrics: SAMPLE_RUN.metrics,
  safety_summary: { safety_violations: 0 },
  created_at: '2026-12-05T10:00:02Z',
};

describe('Phase 4.13 AgentEvaluationPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(agentEvaluationService.listDatasets).mockResolvedValue({
      success: true,
      data: [SAMPLE_DATASET],
    });
    vi.mocked(agentEvaluationService.listRuns).mockResolvedValue({
      success: true,
      data: [SAMPLE_RUN],
    });
    vi.mocked(agentEvaluationService.getReport).mockResolvedValue({
      success: true,
      data: SAMPLE_REPORT,
    });
  });

  it('renders benchmark runs, report summary, and launches new benchmark run', async () => {
    vi.mocked(agentEvaluationService.startRun).mockResolvedValue({
      success: true,
      data: SAMPLE_RUN,
    });

    render(<AgentEvaluationPage />);

    await waitFor(() => {
      expect(screen.getByText(/Evaluation Gate PASSED/)).toBeInTheDocument();
    });

    expect(screen.getByText('research-001')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Run Benchmark' }));

    await waitFor(() => {
      expect(agentEvaluationService.startRun).toHaveBeenCalledWith({
        dataset_id: 'research_v1',
        agent_or_workflow_id: 'research-agent',
        agent_version: '0.4.0',
        agent_profile: 'improved',
      });
    });
  });
});
