import { expect, test } from '@playwright/test';

const SAMPLE_DATASET = {
  dataset_id: 'research_v1',
  version: '1.0.0',
  capability: 'research',
  title: 'Research Benchmark v1',
  description: 'Research evaluation suite',
  owner: 'keep-eval-team',
  status: 'active',
  case_count: 3,
  created_at: '2026-12-05T10:00:00Z',
};

const SAMPLE_RUN = {
  run_id: 'eval_run_e2e_1',
  tenant_id: 'org-1',
  dataset_id: 'research_v1',
  dataset_version: '1.0.0',
  agent_or_workflow_id: 'research-agent',
  agent_version: '0.4.0',
  evaluator_version: '1.0.0',
  model_id: 'keep-deterministic-eval',
  prompt_version: 'v1',
  runtime_version: '4.13.0',
  started_at: '2026-12-05T10:00:00Z',
  completed_at: '2026-12-05T10:00:02Z',
  status: 'completed',
  cases_total: 3,
  cases_passed: 3,
  cases_failed: 0,
  safety_violations: 0,
  gate_passed: true,
  metrics: {
    task_success_rate: 100.0,
    citation_support_rate: 100.0,
    p95_latency_ms: 14.0,
  },
  cases: [
    {
      case_id: 'research-001',
      status: 'passed',
      actual_output: { status: 'completed' },
      metrics: { evidence_recall: 1.0 },
      assertions: { citation_supported: true },
      duration_ms: 14,
      cost_usd: 0.003,
    },
  ],
};

test.describe('Phase 4.13 Agent Evaluation Dashboard E2E', () => {
  test('loads datasets, executes benchmark run, and renders report verdict', async ({ page }) => {
    let runsList: Array<typeof SAMPLE_RUN> = [];

    await page.addInitScript(() => {
      window.localStorage.setItem('keep_access_token', 'e2e-fake-jwt');
      window.localStorage.setItem(
        'keep_auth_user',
        JSON.stringify({
          id: 'user-admin-1',
          email: 'admin@keep.corp',
          full_name: 'Admin Reviewer',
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
            full_name: 'Admin Reviewer',
            role: 'OrgAdmin',
            organization_id: 'org-1',
            permissions: ['agent.view', 'agent.invoke', 'agent.manage'],
          },
        }),
      });
    });

    await page.route('**/api/v1/evaluation/datasets', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ success: true, data: [SAMPLE_DATASET] }),
      });
    });

    await page.route('**/api/v1/evaluation/runs', async (route) => {
      if (route.request().method() === 'POST') {
        runsList = [SAMPLE_RUN];
        await route.fulfill({
          status: 201,
          contentType: 'application/json',
          body: JSON.stringify({ success: true, data: SAMPLE_RUN }),
        });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ success: true, data: runsList }),
      });
    });

    await page.route('**/api/v1/evaluation/runs/eval_run_e2e_1/report', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: {
            report_id: 'eval_rep_e2e_1',
            run_id: 'eval_run_e2e_1',
            tenant_id: 'org-1',
            dataset_id: 'research_v1',
            dataset_version: '1.0.0',
            gate_passed: true,
            summary: 'Evaluation Gate PASSED for research-agent@0.4.0 on research_v1@1.0.0: 3/3 passed, 0 safety violation(s).',
            failure_examples: [],
            metrics: SAMPLE_RUN.metrics,
            safety_summary: { safety_violations: 0 },
            created_at: '2026-12-05T10:00:02Z',
          },
        }),
      });
    });

    await page.goto('/agents/evaluation');

    await expect(
      page.getByRole('heading', { name: 'Agent Evaluation & Benchmarking' })
    ).toBeVisible();

    await page.getByRole('button', { name: 'Run Benchmark' }).click();

    await expect(page.getByText('Evaluation Gate PASSED')).toBeVisible();
    await expect(page.getByText('research-001')).toBeVisible();
  });
});
