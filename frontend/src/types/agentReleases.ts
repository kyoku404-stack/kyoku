export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  message?: string;
}

export type ReleaseStatus =
  | 'draft'
  | 'validating'
  | 'validated'
  | 'staged'
  | 'approved'
  | 'deploying'
  | 'active'
  | 'rejected'
  | 'failed'
  | 'paused'
  | 'rolled_back';

export type DeploymentStatus =
  | 'pending'
  | 'deploying'
  | 'active'
  | 'paused'
  | 'failed'
  | 'rolled_back';

export type DeploymentStrategy = 'all_at_once' | 'canary' | 'manual';

export interface AgentReleaseManifest {
  release_id: string;
  tenant_id: string;
  agent_id: string;
  version: string;
  artifact_digest: string;
  prompt_digest: string;
  config_digest: string;
  tool_versions: string[];
  workflow_version?: string | null;
  created_by: string;
  created_at: string;
  status: ReleaseStatus;
  model_provider: string;
  model_name: string;
}

export interface GateCheckOutcome {
  gate_name: string;
  passed: boolean;
  details: string;
}

export interface ReleaseValidationResult {
  release_id: string;
  status: 'passed' | 'failed' | 'blocked';
  checks_passed: string[];
  checks_failed: string[];
  evaluation_run_id?: string | null;
  validated_at: string;
  check_outcomes: GateCheckOutcome[];
}

export interface Deployment {
  deployment_id: string;
  target_id: string;
  environment: string;
  release_id: string;
  status: DeploymentStatus;
  rollout_percentage: number;
  previous_release_id?: string | null;
  strategy: DeploymentStrategy;
  revision: number;
  approval_id?: string | null;
}

export interface DeploymentRevision {
  rev_id: string;
  deployment_id: string;
  revision: number;
  release_id: string;
  previous_release_id?: string | null;
  action: string;
  actor_id: string;
}

export interface DeploymentHealthSnapshot {
  health_id: string;
  deployment_id: string;
  release_id: string;
  error_rate: number;
  citation_accuracy: number;
  p95_latency_ms: number;
  sample_size: number;
  healthy: boolean;
  incident_id?: string | null;
}

export interface DeploymentHealthDetails {
  deployment: Deployment;
  health_checks: DeploymentHealthSnapshot[];
  revisions: DeploymentRevision[];
}
