import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { AgentIncidentsPage } from '@/pages/AgentIncidentsPage';
import { agentIncidentService } from '@/services/agentIncidentService';
import type { IncidentDetails } from '@/types/agentIncidents';

vi.mock('@/services/agentIncidentService', () => ({
  agentIncidentService: {
    listIncidents: vi.fn(),
    ingestSignal: vi.fn(),
    getDetails: vi.fn(),
    getTimeline: vi.fn(),
    containIncident: vi.fn(),
    recoverIncident: vi.fn(),
    resolveIncident: vi.fn(),
    closeIncident: vi.fn(),
  },
}));

const SAMPLE_DETAILS: IncidentDetails = {
  incident: {
    incident_id: 'inc_001',
    tenant_id: 'org_1',
    title: '[DEPENDENCY] connector_error_rate_high on connector:conn-rag-01',
    description: 'Connector returning 503',
    severity: 'high',
    status: 'open',
    source_type: 'observability',
    source_id: 'sig_001',
    owner_id: 'admin-1',
    category: 'dependency',
    fingerprint: 'fp_1',
    version: 1,
    signal_count: 2,
  },
  resource_links: [],
  verifications: [],
  postmortem: null,
  actions: [],
  recommended_recovery_actions: ['health_check_connector', 'retry_execution', 'resume_workflow'],
};

describe('AgentIncidentsPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(agentIncidentService.listIncidents).mockResolvedValue({
      success: true,
      data: [SAMPLE_DETAILS.incident],
    });
    vi.mocked(agentIncidentService.getDetails).mockResolvedValue({
      success: true,
      data: SAMPLE_DETAILS,
    });
    vi.mocked(agentIncidentService.getTimeline).mockResolvedValue({
      success: true,
      data: [
        {
          event_id: 'evt_1',
          tenant_id: 'org_1',
          incident_id: 'inc_001',
          event_type: 'incident_created',
          actor_id: 'admin-1',
          summary: 'Incident created (high)',
          details: {},
        },
      ],
    });
    vi.mocked(agentIncidentService.containIncident).mockResolvedValue({
      success: true,
      data: {
        action: {
          action_id: 'act_1',
          incident_id: 'inc_001',
          action_type: 'pause_workflow',
          target_type: 'workflow',
          target_id: 'wf-research-01',
          status: 'succeeded',
          requested_by: 'admin-1',
          idempotency_key: 'idem-1',
        },
        incident: { ...SAMPLE_DETAILS.incident, status: 'contained' },
      },
    });
  });

  it('renders incident queue, timeline, and executes containment', async () => {
    render(<AgentIncidentsPage />);

    await waitFor(() => {
      expect(screen.getByText('Agent Incident Management & Recovery')).toBeInTheDocument();
      expect(screen.getByText(/Incident created \(high\)/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Execute Containment' }));

    await waitFor(() => {
      expect(agentIncidentService.containIncident).toHaveBeenCalledWith('inc_001', {
        action_type: 'pause_workflow',
        target_type: 'workflow',
        target_id: 'wf-research-01',
      });
    });
  });
});
