import React from 'react';
import { ExecutionDiagnosticsList } from '@/components/observability/ExecutionDiagnosticsList';
import { ObservabilityOverviewCards } from '@/components/observability/ObservabilityOverviewCards';
import { TraceAndEventsInspector } from '@/components/observability/TraceAndEventsInspector';
import { useAgentObservability } from '@/hooks/useAgentObservability';

export const AgentObservabilityPage: React.FC = () => {
  const {
    overview,
    alerts,
    selectedExecution,
    trace,
    events,
    loading,
    error,
    refresh,
    inspectExecution,
  } = useAgentObservability();

  return (
    <main className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6" aria-label="Agent Monitoring and Observability">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
            Agent Monitoring & Observability
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Distributed traces, correlated structured logs, bounded metrics, and operational alerts.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void refresh()}
          className="rounded border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          Refresh Telemetry
        </button>
      </header>

      {error && (
        <div
          role="alert"
          className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-800 dark:bg-red-950/40 dark:text-red-200"
        >
          {error}
        </div>
      )}

      <ObservabilityOverviewCards overview={overview} />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <ExecutionDiagnosticsList
            executions={overview?.recent_executions ?? []}
            selectedExecutionId={selectedExecution?.execution_id}
            loading={loading}
            onSelect={(exec) => void inspectExecution(exec)}
          />
        </div>
        <div className="lg:col-span-7">
          <TraceAndEventsInspector
            execution={selectedExecution}
            trace={trace}
            events={events}
            alerts={alerts}
          />
        </div>
      </div>
    </main>
  );
};

export default AgentObservabilityPage;
