import { expect, test } from '@playwright/test';

const SAMPLE_APPROVAL = {
  approval_id: 'apr_e2e_101',
  tenant_id: 'org-1',
  requester_id: 'agent-worker-1',
  workflow_execution_id: 'wf_e2e_1',
  action_type: 'knowledge.update_summary',
  action_summary: 'Update Enterprise Security Policy summary to v8',
  action_arguments: { document_id: 'pol-sec-2026', summary_version: 8 },
  action_digest: 'sha256-e2e-digest-101',
  policy_version: 'v1',
  status: 'pending',
  risk_level: 'high',
  required_approvals: 1,
  approval_count: 0,
  rejection_count: 0,
  allowed_approver_roles: ['org_admin'],
  evidence_refs: ['pol-sec-2026:v8'],
  reason: 'Phase 4.11 detected material policy update.',
  idempotency_key: 'idem-e2e-101',
  version: 1,
  created_at: '2026-12-05T10:00:00Z',
  expires_at: '2026-12-05T12:00:00Z',
  decisions: [],
};

test.describe('Phase 4.12 HITL Approval Inbox E2E', () => {
  test('renders approval inbox, inspects details, and approves pending request', async ({ page }) => {
    let currentRecord = { ...SAMPLE_APPROVAL };
    const historyEvents = [
      {
        event_id: 'apa_e2e_1',
        approval_id: 'apr_e2e_101',
        tenant_id: 'org-1',
        action: 'approval.created',
        actor_id: 'agent-worker-1',
        to_status: 'pending',
        action_digest: 'sha256-e2e-digest-101',
        details: {},
        created_at: '2026-12-05T10:00:00Z',
      },
    ];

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

    await page.route('**/api/v1/approvals/metrics', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: {
            tenant_id: 'org-1',
            total_requests: 1,
            pending_count: currentRecord.status === 'pending' ? 1 : 0,
            approved_count: currentRecord.status === 'approved' ? 1 : 0,
            rejected_count: 0,
            expired_count: 0,
            cancelled_count: 0,
            executing_count: 0,
            executed_count: 0,
            failed_count: 0,
            invalidated_count: 0,
            avg_decision_latency_seconds: 10.0,
            oldest_pending_age_seconds: currentRecord.status === 'pending' ? 20.0 : 0.0,
          },
        }),
      });
    });

    await page.route('**/api/v1/approvals?*', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ success: true, data: [currentRecord] }),
      });
    });

    await page.route('**/api/v1/approvals', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ success: true, data: [currentRecord] }),
      });
    });

    await page.route('**/api/v1/approvals/apr_e2e_101/history', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ success: true, data: historyEvents }),
      });
    });

    await page.route('**/api/v1/approvals/apr_e2e_101/approve', async (route) => {
      currentRecord = {
        ...currentRecord,
        status: 'approved',
        approval_count: 1,
        version: 2,
      };
      historyEvents.push({
        event_id: 'apa_e2e_2',
        approval_id: 'apr_e2e_101',
        tenant_id: 'org-1',
        action: 'approval.approved',
        actor_id: 'user-admin-1',
        to_status: 'approved',
        action_digest: 'sha256-e2e-digest-101',
        details: {},
        created_at: '2026-12-05T10:02:00Z',
      });
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ success: true, data: currentRecord }),
      });
    });

    await page.goto('/agents/approvals');

    await expect(
      page.getByRole('heading', { name: 'Human-in-the-Loop Approval Inbox' })
    ).toBeVisible();
    await expect(page.getByText('Update Enterprise Security Policy summary to v8').first()).toBeVisible();
    await expect(page.getByText('sha256-e2e-digest-101')).toBeVisible();

    await page.getByLabel('Reviewer comment').fill('Approved in E2E');
    await page.getByRole('button', { name: 'Approve' }).click();

    await expect(page.getByRole('status')).toContainText('Decision recorded: approved');
  });
});
