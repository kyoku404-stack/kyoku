import React from 'react';
import type { BenchmarkRunResult } from '@/types/agentEvaluation';

interface Props {
  runs: BenchmarkRunResult[];
  selectedRunId?: string;
  loading: boolean;
  onSelect: (run: BenchmarkRunResult) => void;
}

export const EvaluationRunsList: React.FC<Props> = ({
  runs,
  selectedRunId,
  loading,
  onSelect,
}) => {
  return (
    <section
      aria-label="Evaluation Runs History"
      className="rounded-lg border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900"
    >
      <div className="border-b border-slate-200 px-4 py-3 dark:border-slate-800">
        <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
          Benchmark Runs ({runs.length})
        </h2>
      </div>

      {loading ? (
        <div className="p-6 text-center text-sm text-slate-500">Loading evaluation runs...</div>
      ) : runs.length === 0 ? (
        <div className="p-6 text-center text-sm text-slate-500">
          No benchmark runs recorded yet. Launch a benchmark above to inspect results.
        </div>
      ) : (
        <ul role="listbox" aria-label="Benchmark run items" className="divide-y divide-slate-200 dark:divide-slate-800">
          {runs.map((run) => {
            const active = run.run_id === selectedRunId;
            return (
              <li key={run.run_id}>
                <button
                  type="button"
                  role="option"
                  aria-selected={active}
                  onClick={() => onSelect(run)}
                  className={`w-full p-3 text-left transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/60 ${
                    active ? 'bg-indigo-50/70 dark:bg-indigo-950/30' : ''
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                      {run.dataset_id} · {run.agent_or_workflow_id}@{run.agent_version}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold uppercase ${
                        run.gate_passed
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200'
                          : 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200'
                      }`}
                    >
                      {run.gate_passed ? 'Gate Passed' : 'Gate Failed'}
                    </span>
                  </div>
                  <div className="mt-1 flex flex-wrap justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
                    <span>
                      {run.cases_passed}/{run.cases_total} passed · Safety violations: {run.safety_violations}
                    </span>
                    <span>Success: {(run.metrics.task_success_rate ?? 0).toFixed(1)}%</span>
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
