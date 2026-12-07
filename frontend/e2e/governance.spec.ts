import { expect, test } from '@playwright/test';

test('Agent Governance page renders lifecycle, risks, evidence, and report in Chromium', async ({
  page,
}) => {
  const sampleTarget = {
    target_id: 'gov_tgt_e2e_1',
    tenant_id: 'org_e2e',
    target_type: 'workflow',
    external_ref_id: 'wf-fin-analysis-01',
    name: 'Autonomous Financial Analysis',
    purpose: 'Summarize quarterly financials.',
    owner_id: 'admin-1',
    intended_users: ['finance'],
    metadata: { autonomy_level: 'autonomous', external_publishing: true },
    activation_status: 'restricted',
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
            full_name: 'Governance Admin',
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
          full_name: 'Governance Admin',
          role: 'ORG_ADMIN',
          organization_id: 'org_e2e',
        },
      }),
    })
  );

  await page.route('**/api/v1/governance/targets', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ success: true, data: [sampleTarget] }),
    })
  );

  await page.route('**/api/v1/governance/targets/gov_tgt_e2e_1', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: {
          target: sampleTarget,
          applicable_requirements: [
            {
              requirement_id: 'GOV-REQ-002',
              title: 'Phase 4.13 Quality & Safety Evaluation Baseline',
              description: 'Must pass benchmark.',
              category: 'evaluation',
              severity: 'critical',
              applicable_to: ['workflow'],
              required_evidence_types: ['evaluation'],
              version: 1,
              enabled: true,
            },
          ],
          latest_assessment: null,
          latest_decision: {
            decision_id: 'gov_dec_1',
            tenant_id: 'org_e2e',
            target_type: 'workflow',
            target_id: 'gov_tgt_e2e_1',
            status: 'conditionally_approved',
            requirement_version: 1,
            evidence_ids: ['gov_ev_1'],
            reviewer_id: 'admin-1',
            rationale: 'Internal staging only',
            conditions: ['internal_only'],
          },
          risks: [
            {
              risk_id: 'risk_e2e_1',
              tenant_id: 'org_e2e',
              target_type: 'workflow',
              target_id: 'gov_tgt_e2e_1',
              title: 'External Report Hallucination',
              description: 'Unverified financial claim',
              likelihood: 4,
              impact: 3,
              inherent_score: 12,
              residual_score: 12,
              severity: 'high',
              status: 'mitigating',
            },
          ],
          evidence: [
            {
              evidence_id: 'gov_ev_1',
              tenant_id: 'org_e2e',
              target_id: 'gov_tgt_e2e_1',
              source_type: 'evaluation',
              source_record_id: 'eval_run_001',
              requirement_id: 'GOV-REQ-002',
              status: 'verified',
              collected_at: '2026-12-07T10:00:00Z',
            },
          ],
        },
      }),
    })
  );

  await page.route('**/api/v1/governance/reports', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: {
          report_id: 'gov_rpt_e2e_1',
          tenant_id: 'org_e2e',
          target_id: 'gov_tgt_e2e_1',
          target_name: 'Autonomous Financial Analysis',
          target_type: 'workflow',
          activation_status: 'restricted',
          generated_at: '2026-12-07T12:00:00Z',
          requirement_version: 1,
          applicable_requirements: [],
          evidence_references: [{}],
          risks: [{}],
          decisions: [{}],
          unresolved_gaps: [],
          disclaimer: 'Internal KEEP governance summary report; not an official certification.',
        },
      }),
    })
  );

  await page.goto('/agents/governance');
  await expect(page.getByRole('heading', { name: /Agent Governance, Compliance & Risk/i })).toBeVisible();
  await expect(page.getByText('External Report Hallucination')).toBeVisible();
  await expect(page.getByText(/GOV-REQ-002 · evaluation/)).toBeVisible();

  await page.getByRole('button', { name: 'Generate Report' }).click();
  await expect(page.getByText(/Governance Report \(gov_rpt_e2e_1\)/)).toBeVisible();
});
