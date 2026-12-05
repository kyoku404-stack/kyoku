import { useCallback, useEffect, useState } from 'react';
import { agentEvaluationService } from '@/services/agentEvaluationService';
import type {
  BenchmarkRunCreatePayload,
  BenchmarkRunResult,
  EvaluationDatasetSummary,
  EvaluationReportRecord,
  RunComparisonResult,
} from '@/types/agentEvaluation';

export function useAgentEvaluation() {
  const [datasets, setDatasets] = useState<EvaluationDatasetSummary[]>([]);
  const [runs, setRuns] = useState<BenchmarkRunResult[]>([]);
  const [selectedRun, setSelectedRun] = useState<BenchmarkRunResult | null>(null);
  const [report, setReport] = useState<EvaluationReportRecord | null>(null);
  const [comparison, setComparison] = useState<RunComparisonResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadReport = useCallback(async (runId: string) => {
    try {
      const res = await agentEvaluationService.getReport(runId);
      setReport(res.data ?? null);
    } catch {
      setReport(null);
    }
  }, []);

  const refresh = useCallback(
    async (selectRunId?: string) => {
      setLoading(true);
      setError(null);
      try {
        const [dsRes, runsRes] = await Promise.all([
          agentEvaluationService.listDatasets(),
          agentEvaluationService.listRuns(),
        ]);
        setDatasets(dsRes.data ?? []);
        const runItems = runsRes.data ?? [];
        setRuns(runItems);

        const targetId = selectRunId ?? selectedRun?.run_id;
        const next = (targetId ? runItems.find((r) => r.run_id === targetId) : undefined) ?? runItems[0] ?? null;
        setSelectedRun(next);
        if (next) {
          await loadReport(next.run_id);
        } else {
          setReport(null);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load evaluation data.');
      } finally {
        setLoading(false);
      }
    },
    [selectedRun?.run_id, loadReport]
  );

  useEffect(() => {
    void refresh();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const selectRun = useCallback(
    async (run: BenchmarkRunResult) => {
      setSelectedRun(run);
      await loadReport(run.run_id);
    },
    [loadReport]
  );

  const startRun = useCallback(
    async (payload: BenchmarkRunCreatePayload) => {
      setRunning(true);
      setError(null);
      try {
        const res = await agentEvaluationService.startRun(payload);
        await refresh(res.data.run_id);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to execute benchmark run.');
      } finally {
        setRunning(false);
      }
    },
    [refresh]
  );

  const compareRuns = useCallback(async (baselineRunId: string, candidateRunId: string) => {
    setError(null);
    try {
      const res = await agentEvaluationService.compareRuns(baselineRunId, candidateRunId);
      setComparison(res.data ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to compare benchmark runs.');
    }
  }, []);

  return {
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
  };
}
