export type ApprovalStatus =
  | 'pending'
  | 'approved'
  | 'rejected'
  | 'expired'
  | 'cancelled'
  | 'executing'
  | 'executed'
  | 'failed'
  | 'invalidated';

export type DecisionType = 'approve' | 'reject';
export type RiskLevel = 'low' | 'medium' | 'high' | 'critical';

export interface ApprovalDecisionRecord {
  decision_id: string;
  approval_id: string;
  tenant_id: string;
  approver_id: string;
  decision: DecisionType;
  comment?: string | null;
  decided_at: string;
}

export interface ApprovalRequestRecord {
  approval_id: string;
  tenant_id: string;
  requester_id: string;
  workflow_execution_id?: string | null;
  tool_call_id?: string | null;
  action_type: string;
  action_summary: string;
  action_arguments: Record<string, unknown>;
  action_digest: string;
  policy_version: string;
  status: ApprovalStatus;
  risk_level: RiskLevel;
  required_approvals: number;
  approval_count: number;
  rejection_count: number;
  allowed_approver_roles: string[];
  evidence_refs: string[];
  reason: string;
  target_resource_ref?: string | null;
  action_version?: string | null;
  idempotency_key: string;
  version: number;
  execution_claim_id?: string | null;
  execution_outcome?: Record<string, unknown> | null;
  created_at: string;
  expires_at: string;
  decided_at?: string | null;
  executed_at?: string | null;
  decisions: ApprovalDecisionRecord[];
}

export interface ApprovalAuditEventRecord {
  event_id: string;
  approval_id: string;
  tenant_id: string;
  action: string;
  actor_id: string;
  from_status?: string | null;
  to_status?: string | null;
  action_digest: string;
  reason?: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface ApprovalMetrics {
  tenant_id: string;
  total_requests: number;
  pending_count: number;
  approved_count: number;
  rejected_count: number;
  expired_count: number;
  cancelled_count: number;
  executing_count: number;
  executed_count: number;
  failed_count: number;
  invalidated_count: number;
  avg_decision_latency_seconds: number;
  oldest_pending_age_seconds: number;
}

export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  message?: string | null;
}
