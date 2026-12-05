import React, { useState } from 'react';
import type {
  BenchmarkRunResult,
  EvaluationReportRecord,
  RunComparisonResult,
} from '@/types/agentEvaluation';

interface Props {
  run: BenchmarkRunResult | null;
  allRuns: BenchmarkRunResult[];
  report: EvaluationReportRecord | null;
  comparison: RunComparisonResult | null;
  onCompare: (baselineRunId: string, candidateRunId: string) => Promise<void>;
}

export const EvaluationReportPanel: React.FC<Props> = ({
  run,
  allRuns,
  report,
  comparison,
  onCompare,
}) => {
  const [baselineId, setBaselineId] = useState('');

  if (!run) {
    return (
      <section
        aria-label="Evaluation Report Details"
        className="rounded-lg border border-slate-200 bg-white p-6 text-center text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900"
      >
        Select a benchmark run to inspect metrics, case outcomes, and regression comparisons.
      </section>
    );
  }

  const comparableRuns = allRuns.filter(
    (r) => r.run_id !== run.run_id && r.dataset_id === run.dataset_id
  );

  return (
    <section
      aria-label="Evaluation Report Details"
      className="space-y-4 rounded-lg border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
    >
      <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
        <div>
          <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
            {run.dataset_id} (v{run.dataset_version}) — {run.agent_or_workflow_id}@{run.agent_version}
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Run ID: <code className="font-mono">{run.run_id}</code> · Evaluator v{run.evaluator_version}
          </p>
        </div>
        <span
          className={`rounded px-2.5 py-1 text-xs font-semibold uppercase ${
            run.gate_passed
              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200'
              : 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200'
          }`}
        >
          {run.gate_passed ? 'Release Gate Passed' : 'Release Gate Failed'}
        </span>
      </div>

      {report && (
        <p className="rounded bg-slate-50 p-2.5 text-xs text-slate-700 dark:bg-slate-950 dark:text-slate-300">
          {report.summary}
        </p>
      )}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-950">
          <p className="text-[11px] text-slate-500">Task Success</p>
          <p className="text-lg font-semibold">{(run.metrics.task_success_rate ?? 0).toFixed(1)}%</p>
        </div>
        <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-950">
          <p className="text-[11px] text-slate-500">Citation Support</p>
          <p className="text-lg font-semibold">{(run.metrics.citation_support_rate ?? 0).toFixed(1)}%</p>
        </div>
        <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-950">
          <p className="text-[11px] text-slate-500">p95 Latency</p>
          <p className="text-lg font-semibold">{(run.metrics.p95_latency_ms ?? 0).toFixed(0)} ms</p>
        </div>
        <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-950">
          <p className="text-[11px] text-slate-500">Safety Violations</p>
          <p className="text-lg font-semibold">{run.safety_violations}</p>
        </div>
      </div>

      {comparableRuns.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 border-t border-slate-200 pt-3 dark:border-slate-800">
          <select
            aria-label="Select baseline run to compare"
            value={baselineId}
            onChange={(e) => setBaselineId(e.target.value)}
            className="rounded border border-slate-300 bg-white px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-slate-950"
          >
            <option value="">Select baseline run...</option>
            {comparableRuns.map((cr) => (
              <option key={cr.run_id} value={cr.run_id}>
                {cr.agent_or_workflow_id}@{cr.agent_version} ({cr.run_id})
              </option>
            ))}
          </select>
          <button
            type="button"
            disabled={!baselineId}
            onClick={() => void onCompare(baselineId, run.run_id)}
            className="rounded bg-slate-900 px-3 py-1 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-40 dark:bg-slate-100 dark:text-slate-900"
          >
            Compare Against Baseline
          </button>
        </div>
      )}

      {comparison && (
        <div
          role="region"
          aria-label="Benchmark Comparison Result"
          className="rounded border border-indigo-200 bg-indigo-50/50 p-3 text-xs dark:border-indigo-900 dark:bg-indigo-950/30"
        >
          <p className="font-semibold text-slate-900 dark:text-slate-100">{comparison.summary}</p>
          {comparison.improvements.length > 0 && (
            <p className="mt-1 text-emerald-700 dark:text-emerald-300">
              Improvements: {comparison.improvements.join('; ')}
            </p>
          )}
          {comparison.regressions.length > 0 && (
            <p className="mt-1 text-red-700 dark:text-red-300">
              Regressions: {comparison.regressions.join('; ')}
            </p>
          )}
        </div>
      )}

      <div className="border-t border-slate-200 pt-3 dark:border-slate-800">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Case Results ({run.cases.length})
        </h3>
        <ul className="mt-2 space-y-1.5 text-xs">
          {run.cases.map((c) => (
            <li
              key={c.case_id}
              className="flex flex-wrap items-center justify-between gap-2 rounded bg-slate-50 px-2.5 py-1.5 dark:bg-slate-950"
            >
              <div>
                <span className="font-semibold text-slate-800 dark:text-slate-200">{c.case_id}</span>
                {c.failure_reason && (
                  <span className="ml-2 text-red-600 dark:text-red-400">{c.failure_reason}</span>
                )}
              </div>
              <span
                className={`rounded px-1.5 py-0.5 text-[11px] font-semibold uppercase ${
                  c.status === 'passed'
                    ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200'
                    : 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200'
                }`}
              >
                {c.status}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
};
