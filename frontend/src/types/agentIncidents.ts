export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  message?: string;
}

export type IncidentSeverity = 'low' | 'medium' | 'high' | 'critical';
export type IncidentStatus =
  | 'open'
  | 'investigating'
  | 'contained'
  | 'recovering'
  | 'monitoring'
  | 'resolved'
  | 'closed';

export interface Incident {
  incident_id: string;
  tenant_id: string;
  title: string;
  description: string;
  severity: IncidentSeverity;
  status: IncidentStatus;
  source_type: string;
  source_id: string;
  owner_id?: string | null;
  category: string;
  fingerprint: string;
  correlation_id?: string | null;
  version: number;
  signal_count: number;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface IncidentEvent {
  event_id: string;
  tenant_id: string;
  incident_id: string;
  event_type: string;
  actor_id: string;
  summary: string;
  details: Record<string, unknown>;
  created_at?: string | null;
}

export interface IncidentResourceLink {
  link_id: string;
  tenant_id: string;
  incident_id: string;
  resource_type: string;
  resource_id: string;
  impact_level: string;
}

export interface ResponseAction {
  action_id: string;
  incident_id: string;
  action_type: string;
  target_type: string;
  target_id: string;
  status: string;
  requested_by: string;
  idempotency_key: string;
  approval_id?: string | null;
}

export interface ResponseActionAttempt {
  attempt_id: string;
  action_id: string;
  attempt_number: number;
  status: string;
  outcome: Record<string, unknown>;
  error_message?: string | null;
}

export interface IncidentVerification {
  verification_id: string;
  incident_id: string;
  verified_by: string;
  passed: boolean;
  evidence_summary: string;
}

export interface IncidentPostmortem {
  postmortem_id: string;
  incident_id: string;
  root_cause: string;
  impact_summary: string;
  corrective_actions: string[];
  lessons_learned: string;
  author_id: string;
}

export interface IncidentDetails {
  incident: Incident;
  resource_links: IncidentResourceLink[];
  verifications: IncidentVerification[];
  postmortem: IncidentPostmortem | null;
  actions: { action: ResponseAction; attempts: ResponseActionAttempt[] }[];
  recommended_recovery_actions: string[];
}
