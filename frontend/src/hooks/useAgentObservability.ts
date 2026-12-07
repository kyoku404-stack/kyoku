import { useCallback, useEffect, useState } from 'react';
import { agentObservabilityService } from '@/services/agentObservabilityService';
import type {
  AlertRecord,
  ExecutionDiagnosticRecord,
  ObservabilityOverview,
  StructuredLogEvent,
  TraceRecord,
} from '@/types/agentObservability';

export function useAgentObservability() {
  const [overview, setOverview] = useState<ObservabilityOverview | null>(null);
  const [alerts, setAlerts] = useState<AlertRecord[]>([]);
  const [selectedExecution, setSelectedExecution] = useState<ExecutionDiagnosticRecord | null>(null);
  const [trace, setTrace] = useState<TraceRecord | null>(null);
  const [events, setEvents] = useState<StructuredLogEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const inspectExecution = useCallback(async (exec: ExecutionDiagnosticRecord) => {
    setSelectedExecution(exec);
    try {
      const [traceRes, eventsRes] = await Promise.all([
        agentObservabilityService.getTrace(exec.trace_id),
        agentObservabilityService.getExecutionEvents(exec.execution_id),
      ]);
      setTrace(traceRes.data ?? null);
      setEvents(eventsRes.data ?? []);
    } catch {
      setTrace(null);
      setEvents([]);
    }
  }, []);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ovRes, alertRes] = await Promise.all([
        agentObservabilityService.getOverview(),
        agentObservabilityService.listAlerts(),
      ]);
      const ov = ovRes.data ?? null;
      setOverview(ov);
      setAlerts(alertRes.data ?? []);
      const first = ov?.recent_executions?.[0] ?? null;
      if (first) {
        await inspectExecution(first);
      } else {
        setSelectedExecution(null);
        setTrace(null);
        setEvents([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load observability telemetry.');
    } finally {
      setLoading(false);
    }
  }, [inspectExecution]);

  useEffect(() => {
    void refresh();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return {
    overview,
    alerts,
    selectedExecution,
    trace,
    events,
    loading,
    error,
    refresh,
    inspectExecution,
  };
}
