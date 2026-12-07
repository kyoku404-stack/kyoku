import { expect, test } from '@playwright/test';

const SAMPLE_OVERVIEW = {
  tenant_id: 'org-1',
  total_executions: 1,
  succeeded_executions: 0,
  failed_executions: 1,
  error_rate_percent: 100.0,
  p50_latency_ms: 6200,
  p95_latency_ms: 6200,
  total_retries: 2,
  total_tokens: 410,
  active_alerts_count: 1,
  recent_executions: [
    {
      diagnostic_id: 'diag_e2e_1',
      tenant_id: 'org-1',
      execution_id: 'exec-e2e-fail',
      workflow_execution_id: 'exec-e2e-fail',
      agent_id: 'research-agent',
      trace_id: 'trace-e2e-fail',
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

test.describe('Phase 4.14 Agent Observability Dashboard E2E', () => {
  test('renders overview, operational alert, trace spans, and correlated events', async ({ page }) => {
    await page.addInitScript(() => {
      window.localStorage.setItem('keep_access_token', 'e2e-fake-jwt');
      window.localStorage.setItem(
        'keep_auth_user',
        JSON.stringify({
          id: 'user-admin-1',
          email: 'admin@keep.corp',
          full_name: 'Admin Operator',
          role: 'OrgAdmin',
          organization_id: 'org-1',
          permissions: ['agent.view', 'agent.invoke', 'agent.manage'],
        })
      );
    });

    await page.route('**/api/v1/auth/me', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: {
            id: 'user-admin-1',
            email: 'admin@keep.corp',
            full_name: 'Admin Operator',
            role: 'OrgAdmin',
            organization_id: 'org-1',
            permissions: ['agent.view', 'agent.invoke', 'agent.manage'],
          },
        }),
      });
    });

    await page.route('**/api/v1/observability/overview', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ success: true, data: SAMPLE_OVERVIEW }),
      });
    });

    await page.route('**/api/v1/observability/alerts', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: [
            {
              alert_id: 'alrt_e2e_1',
              tenant_id: 'org-1',
              rule_id: 'workflow_failure_spike',
              severity: 'critical',
              title: 'Workflow Failure Rate Spike',
              message: 'Error rate 100.0% exceeded threshold 20.0%.',
              suggested_action: 'Inspect correlated traces.',
              trace_id: 'trace-e2e-fail',
              execution_id: 'exec-e2e-fail',
              status: 'active',
              occurrence_count: 1,
              created_at: '2026-12-05T10:00:00Z',
              updated_at: '2026-12-05T10:00:00Z',
            },
          ],
        }),
      });
    });

    await page.route('**/api/v1/observability/traces/trace-e2e-fail', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: {
            trace_id: 'trace-e2e-fail',
            tenant_id: 'org-1',
            root_operation: 'research.workflow',
            status: 'error',
            total_duration_ms: 6200,
            spans: [
              {
                trace_id: 'trace-e2e-fail',
                span_id: 'span-e2e-1',
                tenant_id: 'org-1',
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
          },
        }),
      });
    });

    await page.route('**/api/v1/observability/executions/exec-e2e-fail/events', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: [
            {
              log_id: 'log_e2e_1',
              timestamp: '2026-12-05T10:00:00Z',
              severity: 'ERROR',
              event_name: 'execution_failed',
              component: 'workflow',
              tenant_id: 'org-1',
              trace_id: 'trace-e2e-fail',
              execution_id: 'exec-e2e-fail',
              error_code: 'CITATION_VALIDATION_FAILED',
              outcome: 'failed',
              details: {},
            },
          ],
        }),
      });
    });

    await page.goto('/agents/observability');

    await expect(
      page.getByRole('heading', { name: 'Agent Monitoring & Observability' })
    ).toBeVisible();
    await expect(page.getByText('Workflow Failure Rate Spike')).toBeVisible();
    await expect(page.getByText('research.workflow')).toBeVisible();
    await expect(page.getByText(/execution_failed/)).toBeVisible();
  });
});
