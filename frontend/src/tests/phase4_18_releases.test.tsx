import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { AgentReleasesPage } from '@/pages/AgentReleasesPage';
import { agentReleaseService } from '@/services/agentReleaseService';
import type { AgentReleaseManifest, Deployment } from '@/types/agentReleases';

vi.mock('@/services/agentReleaseService', () => ({
  agentReleaseService: {
    listReleases: vi.fn(),
    registerRelease: vi.fn(),
    validateRelease: vi.fn(),
    listDeployments: vi.fn(),
    createDeployment: vi.fn(),
    promoteDeployment: vi.fn(),
    pauseDeployment: vi.fn(),
    rollbackDeployment: vi.fn(),
    getDeploymentHealth: vi.fn(),
  },
}));

const SAMPLE_RELEASE: AgentReleaseManifest = {
  release_id: 'research-agent-1.1.0',
  tenant_id: 'org_1',
  agent_id: 'research-agent',
  version: '1.1.0',
  artifact_digest: 'abcdef0123456789abcdef0123456789',
  prompt_digest: '11112222',
  config_digest: '33334444',
  tool_versions: ['knowledge.search@1.4.0'],
  workflow_version: '2.1.0',
  created_by: 'admin-1',
  created_at: '2026-12-08T01:00:00Z',
  status: 'validated',
  model_provider: 'openai',
  model_name: 'gpt-4o',
};

const SAMPLE_DEPLOYMENT: Deployment = {
  deployment_id: 'dep_001',
  target_id: 'research-agent',
  environment: 'production',
  release_id: 'research-agent-1.1.0',
  status: 'deploying',
  rollout_percentage: 25,
  previous_release_id: 'research-agent-1.0.0',
  strategy: 'canary',
  revision: 2,
};

describe('AgentReleasesPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(agentReleaseService.listReleases).mockResolvedValue({
      success: true,
      data: [SAMPLE_RELEASE],
    });
    vi.mocked(agentReleaseService.listDeployments).mockResolvedValue({
      success: true,
      data: [SAMPLE_DEPLOYMENT],
    });
    vi.mocked(agentReleaseService.getDeploymentHealth).mockResolvedValue({
      success: true,
      data: {
        deployment: SAMPLE_DEPLOYMENT,
        health_checks: [
          {
            health_id: 'hlt_1',
            deployment_id: 'dep_001',
            release_id: 'research-agent-1.1.0',
            error_rate: 0.02,
            citation_accuracy: 0.65,
            p95_latency_ms: 820,
            sample_size: 40,
            healthy: false,
            incident_id: 'inc_reg_1',
          },
        ],
        revisions: [
          {
            rev_id: 'rev_1',
            deployment_id: 'dep_001',
            revision: 1,
            release_id: 'research-agent-1.1.0',
            previous_release_id: 'research-agent-1.0.0',
            action: 'deployment_created',
            actor_id: 'admin-1',
          },
        ],
      },
    });
    vi.mocked(agentReleaseService.rollbackDeployment).mockResolvedValue({
      success: true,
      data: {
        ...SAMPLE_DEPLOYMENT,
        status: 'rolled_back',
        release_id: 'research-agent-1.0.0',
        rollout_percentage: 0,
      },
    });
  });

  it('renders releases, canary deployment, health regression, and triggers rollback', async () => {
    render(<AgentReleasesPage />);

    await waitFor(() => {
      expect(screen.getByText('Agent Deployment, Versioning & Releases')).toBeInTheDocument();
      expect(screen.getByText(/incident=inc_reg_1/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Rollback to research-agent-1.0.0/ }));

    await waitFor(() => {
      expect(agentReleaseService.rollbackDeployment).toHaveBeenCalledWith('dep_001', 2);
    });
  });
});
