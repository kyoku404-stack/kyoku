import { useCallback, useEffect, useState } from 'react';
import { agentIncidentService } from '@/services/agentIncidentService';
import type { Incident, IncidentDetails, IncidentEvent } from '@/types/agentIncidents';

export function useAgentIncidents() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>(null);
  const [details, setDetails] = useState<IncidentDetails | null>(null);
  const [timeline, setTimeline] = useState<IncidentEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadIncidents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await agentIncidentService.listIncidents();
      setIncidents(res.data);
      if (res.data.length > 0 && !selectedIncidentId) {
        setSelectedIncidentId(res.data[0].incident_id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load incidents.');
    } finally {
      setLoading(false);
    }
  }, [selectedIncidentId]);

  const loadDetails = useCallback(async (incidentId: string) => {
    setError(null);
    try {
      const [detRes, tlRes] = await Promise.all([
        agentIncidentService.getDetails(incidentId),
        agentIncidentService.getTimeline(incidentId),
      ]);
      setDetails(detRes.data);
      setTimeline(tlRes.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load incident details.');
    }
  }, []);

  useEffect(() => {
    void loadIncidents();
  }, [loadIncidents]);

  useEffect(() => {
    if (selectedIncidentId) {
      void loadDetails(selectedIncidentId);
    }
  }, [selectedIncidentId, loadDetails]);

  const ingestSignal = async (payload: {
    source: string;
    signal_type: string;
    resource_type: string;
    resource_id: string;
  }) => {
    setBusy(true);
    setError(null);
    try {
      const res = await agentIncidentService.ingestSignal(payload);
      setSelectedIncidentId(res.data.incident.incident_id);
      await loadIncidents();
      await loadDetails(res.data.incident.incident_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to ingest signal.');
    } finally {
      setBusy(false);
    }
  };

  const contain = async (payload: {
    action_type: string;
    target_type: string;
    target_id: string;
  }) => {
    if (!selectedIncidentId) return;
    setBusy(true);
    setError(null);
    try {
      await agentIncidentService.containIncident(selectedIncidentId, payload);
      await loadIncidents();
      await loadDetails(selectedIncidentId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to execute containment.');
    } finally {
      setBusy(false);
    }
  };

  const recover = async (payload: {
    action_type: string;
    target_type: string;
    target_id: string;
    high_impact?: boolean;
    approval_id?: string;
  }) => {
    if (!selectedIncidentId) return;
    setBusy(true);
    setError(null);
    try {
      await agentIncidentService.recoverIncident(selectedIncidentId, payload);
      await loadIncidents();
      await loadDetails(selectedIncidentId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to execute recovery.');
    } finally {
      setBusy(false);
    }
  };

  const resolve = async (evidenceSummary: string) => {
    if (!selectedIncidentId) return;
    setBusy(true);
    setError(null);
    try {
      await agentIncidentService.resolveIncident(selectedIncidentId, {
        evidence_summary: evidenceSummary,
        checks: { connector_healthy: true },
        passed: true,
      });
      await loadIncidents();
      await loadDetails(selectedIncidentId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to resolve incident.');
    } finally {
      setBusy(false);
    }
  };

  const close = async (payload: {
    root_cause: string;
    impact_summary: string;
    corrective_actions: string[];
  }) => {
    if (!selectedIncidentId) return;
    setBusy(true);
    setError(null);
    try {
      await agentIncidentService.closeIncident(selectedIncidentId, payload);
      await loadIncidents();
      await loadDetails(selectedIncidentId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to close incident.');
    } finally {
      setBusy(false);
    }
  };

  return {
    incidents,
    selectedIncidentId,
    setSelectedIncidentId,
    details,
    timeline,
    loading,
    busy,
    error,
    ingestSignal,
    contain,
    recover,
    resolve,
    close,
  };
}
