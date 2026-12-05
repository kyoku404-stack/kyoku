import { apiClient } from './api';
import type {
  ApiEnvelope,
  BenchmarkRunCreatePayload,
  BenchmarkRunResult,
  EvaluationDatasetSummary,
  EvaluationReportRecord,
  RunComparisonResult,
} from '@/types/agentEvaluation';

export const agentEvaluationService = {
  async listDatasets(): Promise<ApiEnvelope<EvaluationDatasetSummary[]>> {
    const res = await apiClient.get<ApiEnvelope<EvaluationDatasetSummary[]>>('/evaluation/datasets');
    return res.data;
  },

  async listRuns(datasetId?: string): Promise<ApiEnvelope<BenchmarkRunResult[]>> {
    const res = await apiClient.get<ApiEnvelope<BenchmarkRunResult[]>>('/evaluation/runs', {
      params: datasetId ? { dataset_id: datasetId } : undefined,
    });
    return res.data;
  },

  async startRun(payload: BenchmarkRunCreatePayload): Promise<ApiEnvelope<BenchmarkRunResult>> {
    const res = await apiClient.post<ApiEnvelope<BenchmarkRunResult>>('/evaluation/runs', payload);
    return res.data;
  },

  async getReport(runId: string): Promise<ApiEnvelope<EvaluationReportRecord>> {
    const res = await apiClient.get<ApiEnvelope<EvaluationReportRecord>>(
      `/evaluation/runs/${runId}/report`
    );
    return res.data;
  },

  async compareRuns(
    baselineRunId: string,
    candidateRunId: string
  ): Promise<ApiEnvelope<RunComparisonResult>> {
    const res = await apiClient.post<ApiEnvelope<RunComparisonResult>>('/evaluation/compare', {
      baseline_run_id: baselineRunId,
      candidate_run_id: candidateRunId,
    });
    return res.data;
  },
};
