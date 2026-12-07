export interface ExecutionDiagnosticRecord {
  diagnostic_id: string;
  tenant_id: string;
  execution_id: string;
  workflow_execution_id?: string | null;
  agent_id?: string | null;
  trace_id: string;
  service_version: string;
  started_at: string;
  completed_at?: string | null;
  duration_ms: number;
  retry_count: number;
  token_usage: number;
  outcome: string;
  error_code?: string | null;
}

export interface SpanEvent {
  name: string;
  attributes: Record<string, unknown>;
  timestamp: string;
}

export interface SpanRecord {
  trace_id: string;
  span_id: string;
  parent_span_id?: string | null;
  tenant_id: string;
  service_name: string;
  operation: string;
  component: string;
  status: string;
  duration_ms: number;
  attributes: Record<string, unknown>;
  events: SpanEvent[];
  error_category?: string | null;
  started_at: string;
  ended_at?: string | null;
}

export interface TraceRecord {
  trace_id: string;
  tenant_id: string;
  root_operation: string;
  status: string;
  total_duration_ms: number;
  spans: SpanRecord[];
}

export interface StructuredLogEvent {
  log_id: string;
  timestamp: string;
  severity: string;
  event_name: string;
  component: string;
  tenant_id: string;
  trace_id?: string | null;
  span_id?: string | null;
  execution_id?: string | null;
  error_code?: string | null;
  outcome?: string | null;
  details: Record<string, unknown>;
}

export interface AlertRecord {
  alert_id: string;
  tenant_id: string;
  rule_id: string;
  severity: 'warning' | 'critical';
  title: string;
  message: string;
  suggested_action: string;
  trace_id?: string | null;
  execution_id?: string | null;
  status: 'active' | 'resolved';
  occurrence_count: number;
  created_at: string;
  updated_at: string;
}

export interface ObservabilityOverview {
  tenant_id: string;
  total_executions: number;
  succeeded_executions: number;
  failed_executions: number;
  error_rate_percent: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
  total_retries: number;
  total_tokens: number;
  active_alerts_count: number;
  recent_executions: ExecutionDiagnosticRecord[];
  health: {
    application_status: string;
    database_authoritative_store: string;
    telemetry_subsystem: string;
    exporter_failures: number;
    dropped_traces: number;
  };
}

export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  message?: string | null;
}
