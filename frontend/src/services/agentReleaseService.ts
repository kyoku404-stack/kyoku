import { apiClient } from './api';
import type {
  AgentReleaseManifest,
  ApiEnvelope,
  Deployment,
  DeploymentHealthDetails,
  DeploymentStrategy,
  ReleaseValidationResult,
} from '@/types/agentReleases';

export const agentReleaseService = {
  async listReleases(agentId?: string): Promise<ApiEnvelope<AgentReleaseManifest[]>> {
    const res = await apiClient.get<ApiEnvelope<AgentReleaseManifest[]>>('/releases', {
      params: agentId ? { agent_id: agentId } : undefined,
    });
    return res.data;
  },

  async registerRelease(payload: {
    agent_id: string;
    version: string;
    prompt_text: string;
    config: Record<string, unknown>;
    tool_versions: string[];
    workflow_version?: string | null;
  }): Promise<ApiEnvelope<AgentReleaseManifest>> {
    const res = await apiClient.post<ApiEnvelope<AgentReleaseManifest>>('/releases', payload);
    return res.data;
  },

  async validateRelease(
    releaseId: string,
    payload: {
      evaluation_run_id?: string;
      evaluation_score?: number;
      security_passed?: boolean;
    }
  ): Promise<ApiEnvelope<ReleaseValidationResult>> {
    const res = await apiClient.post<ApiEnvelope<ReleaseValidationResult>>(
      `/releases/${releaseId}/validate`,
      payload
    );
    return res.data;
  },

  async listDeployments(environment?: string): Promise<ApiEnvelope<Deployment[]>> {
    const res = await apiClient.get<ApiEnvelope<Deployment[]>>('/deployments', {
      params: environment ? { environment } : undefined,
    });
    return res.data;
  },

  async createDeployment(payload: {
    target_id: string;
    environment: string;
    release_id: string;
    strategy: DeploymentStrategy;
    previous_release_id?: string | null;
    approval_id?: string | null;
  }): Promise<ApiEnvelope<Deployment>> {
    const res = await apiClient.post<ApiEnvelope<Deployment>>('/deployments', payload);
    return res.data;
  },

  async promoteDeployment(
    deploymentId: string,
    expectedRevision?: number
  ): Promise<ApiEnvelope<Deployment>> {
    const res = await apiClient.post<ApiEnvelope<Deployment>>(
      `/deployments/${deploymentId}/promote`,
      { expected_revision: expectedRevision }
    );
    return res.data;
  },

  async pauseDeployment(
    deploymentId: string,
    expectedRevision?: number
  ): Promise<ApiEnvelope<Deployment>> {
    const res = await apiClient.post<ApiEnvelope<Deployment>>(
      `/deployments/${deploymentId}/pause`,
      { expected_revision: expectedRevision }
    );
    return res.data;
  },

  async rollbackDeployment(
    deploymentId: string,
    expectedRevision?: number
  ): Promise<ApiEnvelope<Deployment>> {
    const res = await apiClient.post<ApiEnvelope<Deployment>>(
      `/deployments/${deploymentId}/rollback`,
      { expected_revision: expectedRevision }
    );
    return res.data;
  },

  async getDeploymentHealth(deploymentId: string): Promise<ApiEnvelope<DeploymentHealthDetails>> {
    const res = await apiClient.get<ApiEnvelope<DeploymentHealthDetails>>(
      `/deployments/${deploymentId}/health`
    );
    return res.data;
  },
};
