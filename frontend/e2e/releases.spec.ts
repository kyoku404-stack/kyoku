import { expect, test } from '@playwright/test';

test('Agent Releases page renders releases, canary deployment, health, and rollback in Chromium', async ({
  page,
}) => {
  const sampleRelease = {
    release_id: 'research-agent-1.1.0',
    tenant_id: 'org_e2e',
    agent_id: 'research-agent',
    version: '1.1.0',
    artifact_digest: 'abcdef0123456789abcdef0123456789',
    prompt_digest: '11112222',
    config_digest: '33334444',
    tool_versions: ['knowledge.search@1.4.0'],
    workflow_version: '2.1.0',
    created_by: 'admin-1',
    created_at: '2026-12-08T01:00:00Z',
    status: 'validated',
    model_provider: 'openai',
    model_name: 'gpt-4o',
  };

  const sampleDeployment = {
    deployment_id: 'dep_e2e_1',
    target_id: 'research-agent',
    environment: 'production',
    release_id: 'research-agent-1.1.0',
    status: 'deploying',
    rollout_percentage: 25,
    previous_release_id: 'research-agent-1.0.0',
    strategy: 'canary',
    revision: 2,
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
            full_name: 'Release Manager',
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
          full_name: 'Release Manager',
          role: 'ORG_ADMIN',
          organization_id: 'org_e2e',
        },
      }),
    })
  );

  await page.route('**/api/v1/releases', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ success: true, data: [sampleRelease] }),
    })
  );

  await page.route('**/api/v1/deployments', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ success: true, data: [sampleDeployment] }),
    })
  );

  await page.route('**/api/v1/deployments/dep_e2e_1/health', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: {
          deployment: sampleDeployment,
          health_checks: [
            {
              health_id: 'hlt_e2e_1',
              deployment_id: 'dep_e2e_1',
              release_id: 'research-agent-1.1.0',
              error_rate: 0.02,
              citation_accuracy: 0.65,
              p95_latency_ms: 820,
              sample_size: 40,
              healthy: false,
              incident_id: 'inc_reg_e2e',
            },
          ],
          revisions: [
            {
              rev_id: 'rev_e2e_1',
              deployment_id: 'dep_e2e_1',
              revision: 1,
              release_id: 'research-agent-1.1.0',
              previous_release_id: 'research-agent-1.0.0',
              action: 'deployment_created',
              actor_id: 'admin-1',
            },
          ],
        },
      }),
    })
  );

  await page.route('**/api/v1/deployments/dep_e2e_1/rollback', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: {
          ...sampleDeployment,
          status: 'rolled_back',
          release_id: 'research-agent-1.0.0',
          rollout_percentage: 0,
        },
      }),
    })
  );

  await page.goto('/agents/releases');
  await expect(page.getByRole('heading', { name: /Agent Deployment, Versioning & Releases/i })).toBeVisible();
  await expect(page.getByText(/incident=inc_reg_e2e/)).toBeVisible();
  await page.getByRole('button', { name: /Rollback to research-agent-1.0.0/ }).click();
});
