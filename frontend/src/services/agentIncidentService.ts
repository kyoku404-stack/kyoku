import { apiClient } from './api';
import type {
  ApiEnvelope,
  Incident,
  IncidentDetails,
  IncidentEvent,
  IncidentPostmortem,
  IncidentVerification,
  ResponseAction,
} from '@/types/agentIncidents';

export const agentIncidentService = {
  async listIncidents(): Promise<ApiEnvelope<Incident[]>> {
    const res = await apiClient.get<ApiEnvelope<Incident[]>>('/incidents');
    return res.data;
  },

  async ingestSignal(payload: {
    source: string;
    signal_type: string;
    resource_type: string;
    resource_id: string;
    correlation_id?: string;
  }): Promise<ApiEnvelope<{ incident: Incident; deduplicated: boolean }>> {
    const res = await apiClient.post<ApiEnvelope<{ incident: Incident; deduplicated: boolean }>>(
      '/incidents/signals',
      payload
    );
    return res.data;
  },

  async getDetails(incidentId: string): Promise<ApiEnvelope<IncidentDetails>> {
    const res = await apiClient.get<ApiEnvelope<IncidentDetails>>(`/incidents/${incidentId}`);
    return res.data;
  },

  async getTimeline(incidentId: string): Promise<ApiEnvelope<IncidentEvent[]>> {
    const res = await apiClient.get<ApiEnvelope<IncidentEvent[]>>(
      `/incidents/${incidentId}/timeline`
    );
    return res.data;
  },

  async containIncident(
    incidentId: string,
    payload: { action_type: string; target_type: string; target_id: string }
  ): Promise<ApiEnvelope<{ action: ResponseAction; incident: Incident }>> {
    const res = await apiClient.post<ApiEnvelope<{ action: ResponseAction; incident: Incident }>>(
      `/incidents/${incidentId}/contain`,
      payload
    );
    return res.data;
  },

  async recoverIncident(
    incidentId: string,
    payload: {
      action_type: string;
      target_type: string;
      target_id: string;
      high_impact?: boolean;
      approval_id?: string;
    }
  ): Promise<ApiEnvelope<{ action: ResponseAction; incident: Incident }>> {
    const res = await apiClient.post<ApiEnvelope<{ action: ResponseAction; incident: Incident }>>(
      `/incidents/${incidentId}/recover`,
      payload
    );
    return res.data;
  },

  async resolveIncident(
    incidentId: string,
    payload: { evidence_summary: string; checks?: Record<string, boolean>; passed?: boolean }
  ): Promise<ApiEnvelope<{ incident: Incident; verification: IncidentVerification }>> {
    const res = await apiClient.post<
      ApiEnvelope<{ incident: Incident; verification: IncidentVerification }>
    >(`/incidents/${incidentId}/resolve`, payload);
    return res.data;
  },

  async closeIncident(
    incidentId: string,
    payload: {
      root_cause: string;
      impact_summary: string;
      corrective_actions: string[];
      lessons_learned?: string;
    }
  ): Promise<ApiEnvelope<{ incident: Incident; postmortem: IncidentPostmortem }>> {
    const res = await apiClient.post<
      ApiEnvelope<{ incident: Incident; postmortem: IncidentPostmortem }>
    >(`/incidents/${incidentId}/close`, payload);
    return res.data;
  },
};
