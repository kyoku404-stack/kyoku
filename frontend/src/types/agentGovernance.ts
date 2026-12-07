export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  message?: string;
}

export type GovernanceTargetType = 'agent' | 'tool' | 'workflow';
export type TargetActivationStatus = 'pending' | 'active' | 'restricted' | 'suspended' | 'blocked';
export type GovernanceDecisionStatus =
  | 'pending_review'
  | 'approved'
  | 'conditionally_approved'
  | 'rejected'
  | 'suspended'
  | 'expired';

export interface GovernanceTarget {
  target_id: string;
  tenant_id: string;
  target_type: GovernanceTargetType;
  external_ref_id: string;
  name: string;
  purpose: string;
  owner_id: string;
  intended_users: string[];
  metadata: Record<string, unknown>;
  activation_status: TargetActivationStatus;
  created_at?: string | null;
}

export interface GovernanceRequirement {
  requirement_id: string;
  title: string;
  description: string;
  category: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  applicable_to: string[];
  required_evidence_types: string[];
  version: number;
  enabled: boolean;
}

export interface GovernanceFinding {
  finding_id: string;
  tenant_id: string;
  assessment_id: string;
  requirement_id: string;
  severity: string;
  status: string;
  title: string;
  details: string;
}

export interface GovernanceAssessment {
  assessment_id: string;
  tenant_id: string;
  target_id: string;
  requirement_version: number;
  status: 'in_progress' | 'needs_reassessment' | 'ready_for_review' | 'completed';
  applicable_requirement_ids: string[];
  satisfied_requirement_ids: string[];
  unsatisfied_requirement_ids: string[];
  findings: GovernanceFinding[];
  summary: string;
  created_at?: string | null;
}

export interface GovernanceDecision {
  decision_id: string;
  tenant_id: string;
  target_type: string;
  target_id: string;
  status: GovernanceDecisionStatus;
  requirement_version: number;
  evidence_ids: string[];
  reviewer_id?: string | null;
  rationale: string;
  conditions: string[];
  review_due_at?: string | null;
  created_at?: string | null;
}

export interface RiskRecord {
  risk_id: string;
  tenant_id: string;
  target_type: string;
  target_id: string;
  title: string;
  description: string;
  likelihood: number;
  impact: number;
  inherent_score: number;
  residual_score: number;
  severity: 'low' | 'moderate' | 'high' | 'critical';
  owner_id?: string | null;
  status: 'identified' | 'assessed' | 'mitigating' | 'accepted' | 'resolved';
  created_at?: string | null;
}

export interface EvidenceReference {
  evidence_id: string;
  tenant_id: string;
  target_id: string;
  source_type: string;
  source_record_id: string;
  requirement_id: string;
  source_version?: string | null;
  status: 'pending_verification' | 'verified' | 'stale' | 'rejected';
  collected_at: string;
}

export interface GovernanceTargetProfile {
  target: GovernanceTarget;
  applicable_requirements: GovernanceRequirement[];
  latest_assessment: GovernanceAssessment | null;
  latest_decision: GovernanceDecision | null;
  risks: RiskRecord[];
  evidence: EvidenceReference[];
}

export interface GovernanceReport {
  report_id: string;
  tenant_id: string;
  target_id: string;
  target_name: string;
  target_type: string;
  activation_status: string;
  generated_at: string;
  requirement_version: number;
  applicable_requirements: Record<string, unknown>[];
  evidence_references: Record<string, unknown>[];
  risks: Record<string, unknown>[];
  decisions: Record<string, unknown>[];
  unresolved_gaps: Record<string, unknown>[];
  disclaimer: string;
}
