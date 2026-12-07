import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { AgentObservabilityPage } from '@/pages/AgentObservabilityPage';
import { agentObservabilityService } from '@/services/agentObservabilityService';
import type {
  AlertRecord,
  ObservabilityOverview,
  StructuredLogEvent,
  TraceRecord,
} from '@/types/agentObservability';

vi.mock('@/services/agentObservabilityService', () => ({
  agentObservabilityService: {
    getOverview: vi.fn(),
    listAlerts: vi.fn(),
    getExecutionEvents: vi.fn(),
    getTrace: vi.fn(),
  },
}));

const SAMPLE_OVERVIEW: ObservabilityOverview = {
  tenant_id: 'org_1',
  total_executions: 2,
  succeeded_executions: 1,
  failed_executions: 1,
  error_rate_percent: 50.0,
  p50_latency_ms: 420,
  p95_latency_ms: 6200,
  total_retries: 2,
  total_tokens: 640,
  active_alerts_count: 1,
  recent_executions: [
    {
      diagnostic_id: 'diag_1',
      tenant_id: 'org_1',
      execution_id: 'exec-fail-1',
      workflow_execution_id: 'exec-fail-1',
      agent_id: 'research-agent',
      trace_id: 'trace-fail-1',
      service_version: '4.14.0',
      started_at: '2026-12-05T10:00:00Z',
      duration_ms: 6200,
      retry_count: 2,
      token_usage: 410,
      outcome: 'failed',
      error_code: 'CITATION_VALIDATION_FAILED',
    },
  ],
  health: {
    application_status: 'healthy',
    database_authoritative_store: 'healthy',
    telemetry_subsystem: 'healthy',
    exporter_failures: 0,
    dropped_traces: 0,
  },
};

const SAMPLE_ALERTS: AlertRecord[] = [
  {
    alert_id: 'alrt_1',
    tenant_id: 'org_1',
    rule_id: 'workflow_failure_spike',
    severity: 'critical',
    title: 'Workflow Failure Rate Spike',
    message: 'Error rate 50.0% exceeded threshold 20.0%.',
    suggested_action: 'Inspect correlated traces.',
    trace_id: 'trace-fail-1',
    execution_id: 'exec-fail-1',
    status: 'active',
    occurrence_count: 1,
    created_at: '2026-12-05T10:00:00Z',
    updated_at: '2026-12-05T10:00:00Z',
  },
];

const SAMPLE_TRACE: TraceRecord = {
  trace_id: 'trace-fail-1',
  tenant_id: 'org_1',
  root_operation: 'research.workflow',
  status: 'error',
  total_duration_ms: 6200,
  spans: [
    {
      trace_id: 'trace-fail-1',
      span_id: 'span-1',
      tenant_id: 'org_1',
      service_name: 'keep-backend',
      operation: 'research.workflow',
      component: 'runtime',
      status: 'error',
      duration_ms: 6200,
      attributes: {},
      events: [],
      started_at: '2026-12-05T10:00:00Z',
    },
  ],
};

const SAMPLE_EVENTS: StructuredLogEvent[] = [
  {
    log_id: 'log_1',
    timestamp: '2026-12-05T10:00:00Z',
    severity: 'ERROR',
    event_name: 'execution_failed',
    component: 'workflow',
    tenant_id: 'org_1',
    trace_id: 'trace-fail-1',
    execution_id: 'exec-fail-1',
    error_code: 'CITATION_VALIDATION_FAILED',
    outcome: 'failed',
    details: {},
  },
];

describe('Phase 4.14 AgentObservabilityPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(agentObservabilityService.getOverview).mockResolvedValue({
      success: true,
      data: SAMPLE_OVERVIEW,
    });
    vi.mocked(agentObservabilityService.listAlerts).mockResolvedValue({
      success: true,
      data: SAMPLE_ALERTS,
    });
    vi.mocked(agentObservabilityService.getTrace).mockResolvedValue({
      success: true,
      data: SAMPLE_TRACE,
    });
    vi.mocked(agentObservabilityService.getExecutionEvents).mockResolvedValue({
      success: true,
      data: SAMPLE_EVENTS,
    });
  });

  it('renders overview cards, active alerts, trace spans, and correlated logs', async () => {
    render(<AgentObservabilityPage />);

    await waitFor(() => {
      expect(screen.getByText('Workflow Failure Rate Spike')).toBeInTheDocument();
    });

    expect(screen.getByText('research.workflow')).toBeInTheDocument();
    expect(screen.getByText(/execution_failed/)).toBeInTheDocument();
  });
});
