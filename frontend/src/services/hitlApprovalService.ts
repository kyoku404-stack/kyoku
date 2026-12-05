import { apiClient } from './api';
import type {
  ApiEnvelope,
  ApprovalAuditEventRecord,
  ApprovalMetrics,
  ApprovalRequestRecord,
  ApprovalStatus,
  RiskLevel,
} from '@/types/hitlApprovals';

export const hitlApprovalService = {
  async listApprovals(params?: {
    status?: ApprovalStatus;
    risk_level?: RiskLevel;
    action_type?: string;
    limit?: number;
    offset?: number;
  }): Promise<ApiEnvelope<ApprovalRequestRecord[]>> {
    const res = await apiClient.get<ApiEnvelope<ApprovalRequestRecord[]>>('/approvals', { params });
    return res.data;
  },

  async getApproval(approvalId: string): Promise<ApiEnvelope<ApprovalRequestRecord>> {
    const res = await apiClient.get<ApiEnvelope<ApprovalRequestRecord>>(`/approvals/${approvalId}`);
    return res.data;
  },

  async approveRequest(approvalId: string, comment?: string): Promise<ApiEnvelope<ApprovalRequestRecord>> {
    const res = await apiClient.post<ApiEnvelope<ApprovalRequestRecord>>(
      `/approvals/${approvalId}/approve`,
      { decision: 'approve', comment: comment || undefined }
    );
    return res.data;
  },

  async rejectRequest(approvalId: string, comment?: string): Promise<ApiEnvelope<ApprovalRequestRecord>> {
    const res = await apiClient.post<ApiEnvelope<ApprovalRequestRecord>>(
      `/approvals/${approvalId}/reject`,
      { decision: 'reject', comment: comment || undefined }
    );
    return res.data;
  },

  async cancelRequest(approvalId: string, reason: string): Promise<ApiEnvelope<ApprovalRequestRecord>> {
    const res = await apiClient.post<ApiEnvelope<ApprovalRequestRecord>>(
      `/approvals/${approvalId}/cancel`,
      { reason }
    );
    return res.data;
  },

  async getHistory(approvalId: string): Promise<ApiEnvelope<ApprovalAuditEventRecord[]>> {
    const res = await apiClient.get<ApiEnvelope<ApprovalAuditEventRecord[]>>(
      `/approvals/${approvalId}/history`
    );
    return res.data;
  },

  async getMetrics(): Promise<ApiEnvelope<ApprovalMetrics>> {
    const res = await apiClient.get<ApiEnvelope<ApprovalMetrics>>('/approvals/metrics');
    return res.data;
  },
};
