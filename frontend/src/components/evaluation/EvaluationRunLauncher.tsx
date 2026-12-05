import React, { useState } from 'react';
import type {
  AgentProfile,
  BenchmarkRunCreatePayload,
  EvaluationDatasetSummary,
} from '@/types/agentEvaluation';

interface Props {
  datasets: EvaluationDatasetSummary[];
  running: boolean;
  onStartRun: (payload: BenchmarkRunCreatePayload) => Promise<void>;
}

export const EvaluationRunLauncher: React.FC<Props> = ({ datasets, running, onStartRun }) => {
  const [datasetId, setDatasetId] = useState('research_v1');
  const [agentId, setAgentId] = useState('research-agent');
  const [agentVersion, setAgentVersion] = useState('0.4.0');
  const [profile, setProfile] = useState<AgentProfile>('improved');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void onStartRun({
      dataset_id: datasetId,
      agent_or_workflow_id: agentId,
      agent_version: agentVersion,
      agent_profile: profile,
    });
  };

  return (
    <form
      onSubmit={handleSubmit}
      aria-label="Run Evaluation Benchmark"
      className="grid grid-cols-1 gap-3 rounded-lg border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-5 dark:border-slate-800 dark:bg-slate-900"
    >
      <label className="text-xs font-medium text-slate-700 dark:text-slate-300">
        Dataset
        <select
          aria-label="Evaluation dataset"
          value={datasetId}
          onChange={(e) => setDatasetId(e.target.value)}
          className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          {datasets.length === 0 ? (
            <option value="research_v1">research_v1</option>
          ) : (
            datasets.map((ds) => (
              <option key={ds.dataset_id} value={ds.dataset_id}>
                {ds.dataset_id} (v{ds.version})
              </option>
            ))
          )}
        </select>
      </label>

      <label className="text-xs font-medium text-slate-700 dark:text-slate-300">
        Target Agent / Workflow
        <input
          type="text"
          aria-label="Target agent"
          value={agentId}
          onChange={(e) => setAgentId(e.target.value)}
          className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-950"
        />
      </label>

      <label className="text-xs font-medium text-slate-700 dark:text-slate-300">
        Agent Version
        <input
          type="text"
          aria-label="Agent version"
          value={agentVersion}
          onChange={(e) => setAgentVersion(e.target.value)}
          className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-950"
        />
      </label>

      <label className="text-xs font-medium text-slate-700 dark:text-slate-300">
        Evaluation Profile
        <select
          aria-label="Evaluation profile"
          value={profile}
          onChange={(e) => setProfile(e.target.value as AgentProfile)}
          className="mt-1 w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="improved">Improved (v0.4)</option>
          <option value="baseline">Baseline (v0.3)</option>
          <option value="unsafe_bypass">Adversarial Unsafe Bypass</option>
        </select>
      </label>

      <div className="flex items-end">
        <button
          type="submit"
          disabled={running}
          className="w-full rounded bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          {running ? 'Running...' : 'Run Benchmark'}
        </button>
      </div>
    </form>
  );
};
