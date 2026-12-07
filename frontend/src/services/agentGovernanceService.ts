import { apiClient } from './api';
import type {
  ApiEnvelope,
  EvidenceReference,
  GovernanceAssessment,
  GovernanceDecision,
  GovernanceDecisionStatus,
  GovernanceReport,
  GovernanceRequirement,
  GovernanceTarget,
  GovernanceTargetProfile,
  GovernanceTargetType,
  RiskRecord,
} from '@/types/agentGovernance';

export const agentGovernanceService = {
  async listTargets(): Promise<ApiEnvelope<GovernanceTarget[]>> {
    const res = await apiClient.get<ApiEnvelope<GovernanceTarget[]>>('/governance/targets');
    return res.data;
  },

  async registerTarget(payload: {
    target_type: GovernanceTargetType;
    external_ref_id: string;
    name: string;
    purpose: string;
    intended_users?: string[];
    metadata?: Record<string, unknown>;
  }): Promise<ApiEnvelope<GovernanceTarget>> {
    const res = await apiClient.post<ApiEnvelope<GovernanceTarget>>('/governance/targets', payload);
    return res.data;
  },

  async getTargetProfile(targetId: string): Promise<ApiEnvelope<GovernanceTargetProfile>> {
    const res = await apiClient.get<ApiEnvelope<GovernanceTargetProfile>>(
      `/governance/targets/${targetId}`
    );
    return res.data;
  },

  async listRequirements(targetId?: string): Promise<ApiEnvelope<GovernanceRequirement[]>> {
    const res = await apiClient.get<ApiEnvelope<GovernanceRequirement[]>>(
      '/governance/requirements',
      { params: targetId ? { target_id: targetId } : undefined }
    );
    return res.data;
  },

  async runAssessment(targetId: string): Promise<ApiEnvelope<GovernanceAssessment>> {
    const res = await apiClient.post<ApiEnvelope<GovernanceAssessment>>('/governance/assessments', {
      target_id: targetId,
    });
    return res.data;
  },

  async attachEvidence(payload: {
    target_id: string;
    source_type: string;
    source_record_id: string;
    requirement_id: string;
    source_version?: string;
  }): Promise<ApiEnvelope<EvidenceReference>> {
    const res = await apiClient.post<ApiEnvelope<EvidenceReference>>(
      '/governance/evidence',
      payload
    );
    return res.data;
  },

  async createRisk(payload: {
    target_type: GovernanceTargetType;
    target_id: string;
    title: string;
    description: string;
    likelihood: number;
    impact: number;
  }): Promise<ApiEnvelope<RiskRecord>> {
    const res = await apiClient.post<ApiEnvelope<RiskRecord>>('/governance/risks', payload);
    return res.data;
  },

  async recordDecision(payload: {
    target_id: string;
    status: GovernanceDecisionStatus;
    rationale: string;
    conditions?: string[];
  }): Promise<ApiEnvelope<GovernanceDecision>> {
    const res = await apiClient.post<ApiEnvelope<GovernanceDecision>>(
      '/governance/decisions',
      payload
    );
    return res.data;
  },

  async suspendDecision(
    decisionId: string,
    rationale: string
  ): Promise<ApiEnvelope<GovernanceDecision>> {
    const res = await apiClient.post<ApiEnvelope<GovernanceDecision>>(
      `/governance/decisions/${decisionId}/suspend`,
      { rationale }
    );
    return res.data;
  },

  async generateReport(targetId: string): Promise<ApiEnvelope<GovernanceReport>> {
    const res = await apiClient.post<ApiEnvelope<GovernanceReport>>('/governance/reports', {
      target_id: targetId,
    });
    return res.data;
  },
};
