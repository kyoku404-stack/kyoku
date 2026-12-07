import React from 'react';
import type { ExecutionDiagnosticRecord } from '@/types/agentObservability';

interface Props {
  executions: ExecutionDiagnosticRecord[];
  selectedExecutionId?: string;
  loading: boolean;
  onSelect: (exec: ExecutionDiagnosticRecord) => void;
}

export const ExecutionDiagnosticsList: React.FC<Props> = ({
  executions,
  selectedExecutionId,
  loading,
  onSelect,
}) => {
  return (
    <section
      aria-label="Recent Agent Executions"
      className="rounded-lg border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900"
    >
      <div className="border-b border-slate-200 px-4 py-3 dark:border-slate-800">
        <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
          Execution Diagnostics ({executions.length})
        </h2>
      </div>

      {loading ? (
        <div className="p-6 text-center text-sm text-slate-500">Loading execution telemetry...</div>
      ) : executions.length === 0 ? (
        <div className="p-6 text-center text-sm text-slate-500">No executions recorded yet.</div>
      ) : (
        <ul role="listbox" aria-label="Execution diagnostic items" className="divide-y divide-slate-200 dark:divide-slate-800">
          {executions.map((exec) => {
            const active = exec.execution_id === selectedExecutionId;
            return (
              <li key={exec.execution_id}>
                <button
                  type="button"
                  role="option"
                  aria-selected={active}
                  onClick={() => onSelect(exec)}
                  className={`w-full p-3 text-left transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/60 ${
                    active ? 'bg-indigo-50/70 dark:bg-indigo-950/30' : ''
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                      {exec.agent_id ?? 'agent'} · {exec.execution_id}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold uppercase ${
                        exec.outcome === 'succeeded'
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200'
                          : 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200'
                      }`}
                    >
                      {exec.outcome}
                    </span>
                  </div>
                  <div className="mt-1 flex flex-wrap justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
                    <span>Trace: {exec.trace_id}</span>
                    <span>
                      {exec.duration_ms}ms · {exec.retry_count} retries
                    </span>
                  </div>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
};
