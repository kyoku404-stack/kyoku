import { apiClient } from './api';
import type {
  AlertRecord,
  ApiEnvelope,
  ObservabilityOverview,
  StructuredLogEvent,
  TraceRecord,
} from '@/types/agentObservability';

export const agentObservabilityService = {
  async getOverview(): Promise<ApiEnvelope<ObservabilityOverview>> {
    const res = await apiClient.get<ApiEnvelope<ObservabilityOverview>>('/observability/overview');
    return res.data;
  },

  async listAlerts(): Promise<ApiEnvelope<AlertRecord[]>> {
    const res = await apiClient.get<ApiEnvelope<AlertRecord[]>>('/observability/alerts');
    return res.data;
  },

  async getExecutionEvents(executionId: string): Promise<ApiEnvelope<StructuredLogEvent[]>> {
    const res = await apiClient.get<ApiEnvelope<StructuredLogEvent[]>>(
      `/observability/executions/${executionId}/events`
    );
    return res.data;
  },

  async getTrace(traceId: string): Promise<ApiEnvelope<TraceRecord>> {
    const res = await apiClient.get<ApiEnvelope<TraceRecord>>(`/observability/traces/${traceId}`);
    return res.data;
  },
};
