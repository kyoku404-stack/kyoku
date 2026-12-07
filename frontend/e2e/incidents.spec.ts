import { expect, test } from '@playwright/test';

test('Agent Incidents page renders queue, timeline, and containment in Chromium', async ({
  page,
}) => {
  const sampleIncident = {
    incident_id: 'inc_e2e_1',
    tenant_id: 'org_e2e',
    title: '[DEPENDENCY] connector_error_rate_high on connector:conn-rag-01',
    description: 'Retrieval connector returning 503',
    severity: 'high',
    status: 'open',
    source_type: 'observability',
    source_id: 'sig_e2e_1',
    owner_id: 'admin-1',
    category: 'dependency',
    fingerprint: 'fp_e2e',
    version: 1,
    signal_count: 1,
  };

  await page.addInitScript(() => {
    localStorage.setItem(
      'keep_auth_storage',
      JSON.stringify({
        state: {
          accessToken: 'e2e-token',
          isAuthenticated: true,
          user: {
            id: 'admin-1',
            email: 'admin@keep.corp',
            full_name: 'Incident Commander',
            role: 'ORG_ADMIN',
            organization_id: 'org_e2e',
          },
        },
        version: 0,
      })
    );
  });

  await page.route('**/api/v1/auth/me', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: {
          id: 'admin-1',
          email: 'admin@keep.corp',
          full_name: 'Incident Commander',
          role: 'ORG_ADMIN',
          organization_id: 'org_e2e',
        },
      }),
    })
  );

  await page.route('**/api/v1/incidents', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ success: true, data: [sampleIncident] }),
    })
  );

  await page.route('**/api/v1/incidents/inc_e2e_1', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: {
          incident: sampleIncident,
          resource_links: [],
          verifications: [],
          postmortem: null,
          actions: [],
          recommended_recovery_actions: ['health_check_connector', 'retry_execution'],
        },
      }),
    })
  );

  await page.route('**/api/v1/incidents/inc_e2e_1/timeline', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: [
          {
            event_id: 'evt_e2e_1',
            tenant_id: 'org_e2e',
            incident_id: 'inc_e2e_1',
            event_type: 'incident_created',
            actor_id: 'admin-1',
            summary: 'Connector outage detected',
            details: {},
          },
        ],
      }),
    })
  );

  await page.route('**/api/v1/incidents/inc_e2e_1/contain', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: {
          action: {
            action_id: 'act_e2e_1',
            incident_id: 'inc_e2e_1',
            action_type: 'pause_workflow',
            target_type: 'workflow',
            target_id: 'wf-research-01',
            status: 'succeeded',
            requested_by: 'admin-1',
            idempotency_key: 'idem-e2e-1',
          },
          incident: { ...sampleIncident, status: 'contained' },
        },
      }),
    })
  );

  await page.goto('/agents/incidents');
  await expect(page.getByRole('heading', { name: /Agent Incident Management & Recovery/i })).toBeVisible();
  await expect(page.getByText('Connector outage detected')).toBeVisible();
  await page.getByRole('button', { name: 'Execute Containment' }).click();
});
