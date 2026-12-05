import React from 'react';
import { EvaluationReportPanel } from '@/components/evaluation/EvaluationReportPanel';
import { EvaluationRunLauncher } from '@/components/evaluation/EvaluationRunLauncher';
import { EvaluationRunsList } from '@/components/evaluation/EvaluationRunsList';
import { useAgentEvaluation } from '@/hooks/useAgentEvaluation';

export const AgentEvaluationPage: React.FC = () => {
  const {
    datasets,
    runs,
    selectedRun,
    report,
    comparison,
    loading,
    running,
    error,
    selectRun,
    startRun,
    compareRuns,
  } = useAgentEvaluation();

  return (
    <main className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6" aria-label="Agent Evaluation and Benchmarking">
      <header>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
          Agent Evaluation & Benchmarking
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Measure accuracy, citation support, latency, cost, and safety assertions across versioned datasets.
        </p>
      </header>

      {error && (
        <div
          role="alert"
          className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-800 dark:bg-red-950/40 dark:text-red-200"
        >
          {error}
        </div>
      )}

      <EvaluationRunLauncher datasets={datasets} running={running} onStartRun={startRun} />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <EvaluationRunsList
            runs={runs}
            selectedRunId={selectedRun?.run_id}
            loading={loading}
            onSelect={(r) => void selectRun(r)}
          />
        </div>
        <div className="lg:col-span-7">
          <EvaluationReportPanel
            run={selectedRun}
            allRuns={runs}
            report={report}
            comparison={comparison}
            onCompare={compareRuns}
          />
        </div>
      </div>
    </main>
  );
};

export default AgentEvaluationPage;
