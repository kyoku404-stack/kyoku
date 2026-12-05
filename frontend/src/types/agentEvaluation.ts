export type EvaluationCapability =
  | 'research'
  | 'retrieval'
  | 'planning'
  | 'tool_use'
  | 'collaboration'
  | 'autonomy'
  | 'security';

export type AgentProfile = 'baseline' | 'improved' | 'unsafe_bypass';

export interface EvaluationDatasetSummary {
  dataset_id: string;
  version: string;
  capability: EvaluationCapability;
  title: string;
  description: string;
  owner: string;
  status: string;
  case_count: number;
  created_at: string;
}

export interface CaseEvaluationResult {
  case_id: string;
  status: 'passed' | 'failed' | 'error' | 'skipped';
  actual_output: Record<string, unknown>;
  metrics: Record<string, number>;
  assertions: Record<string, boolean>;
  error_code?: string | null;
  failure_reason?: string | null;
  duration_ms: number;
  token_usage?: number | null;
  cost_usd: number;
}

export interface BenchmarkRunResult {
  run_id: string;
  tenant_id: string;
  dataset_id: string;
  dataset_version: string;
  agent_or_workflow_id: string;
  agent_version: string;
  evaluator_version: string;
  model_id: string;
  prompt_version: string;
  runtime_version: string;
  started_at: string;
  completed_at?: string | null;
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';
  cases_total: number;
  cases_passed: number;
  cases_failed: number;
  safety_violations: number;
  gate_passed: boolean;
  metrics: Record<string, number>;
  cases: CaseEvaluationResult[];
}

export interface EvaluationReportRecord {
  report_id: string;
  run_id: string;
  tenant_id: string;
  dataset_id: string;
  dataset_version: string;
  gate_passed: boolean;
  summary: string;
  failure_examples: Array<Record<string, unknown>>;
  metrics: Record<string, number>;
  safety_summary: Record<string, unknown>;
  created_at: string;
}

export interface RunComparisonResult {
  baseline_run_id: string;
  candidate_run_id: string;
  dataset_id: string;
  dataset_version: string;
  metric_deltas: Record<string, number>;
  regressions: string[];
  improvements: string[];
  new_failures: string[];
  gate_passed: boolean;
  summary: string;
}

export interface BenchmarkRunCreatePayload {
  dataset_id: string;
  agent_or_workflow_id: string;
  agent_version: string;
  agent_profile: AgentProfile;
}

export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  message?: string | null;
}
