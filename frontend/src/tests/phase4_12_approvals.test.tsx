import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { ApprovalInboxPage } from '@/pages/ApprovalInboxPage';
import { hitlApprovalService } from '@/services/hitlApprovalService';
import type { ApprovalAuditEventRecord, ApprovalMetrics, ApprovalRequestRecord } from '@/types/hitlApprovals';

vi.mock('@/services/hitlApprovalService', () => ({
  hitlApprovalService: {
    listApprovals: vi.fn(),
    getMetrics: vi.fn(),
    getHistory: vi.fn(),
    approveRequest: vi.fn(),
    rejectRequest: vi.fn(),
    cancelRequest: vi.fn(),
  },
}));

const SAMPLE_PENDING: ApprovalRequestRecord = {
  approval_id: 'apr_demo_101',
  tenant_id: 'org_1',
  requester_id: 'agent_workflow_1',
  workflow_execution_id: 'wf_exec_99',
  action_type: 'knowledge.update_summary',
  action_summary: 'Update Enterprise Security Policy summary to v8',
  action_arguments: { document_id: 'pol-sec-2026', summary_version: 8 },
  action_digest: 'abc123digest',
  policy_version: 'v1',
  status: 'pending',
  risk_level: 'high',
  required_approvals: 1,
  approval_count: 0,
  rejection_count: 0,
  allowed_approver_roles: ['org_admin'],
  evidence_refs: ['pol-sec-2026:v8'],
  reason: 'Phase 4.11 detected material policy change.',
  idempotency_key: 'idem-101',
  version: 1,
  created_at: '2026-12-05T10:00:00Z',
  expires_at: '2026-12-05T11:00:00Z',
  decisions: [],
};

const SAMPLE_METRICS: ApprovalMetrics = {
  tenant_id: 'org_1',
  total_requests: 1,
  pending_count: 1,
  approved_count: 0,
  rejected_count: 0,
  expired_count: 0,
  cancelled_count: 0,
  executing_count: 0,
  executed_count: 0,
  failed_count: 0,
  invalidated_count: 0,
  avg_decision_latency_seconds: 12.5,
  oldest_pending_age_seconds: 30.0,
};

const SAMPLE_HISTORY: ApprovalAuditEventRecord[] = [
  {
    event_id: 'apa_1',
    approval_id: 'apr_demo_101',
    tenant_id: 'org_1',
    action: 'approval.created',
    actor_id: 'agent_workflow_1',
    to_status: 'pending',
    action_digest: 'abc123digest',
    details: {},
    created_at: '2026-12-05T10:00:00Z',
  },
];

describe('Phase 4.12 ApprovalInboxPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(hitlApprovalService.listApprovals).mockResolvedValue({
      success: true,
      data: [SAMPLE_PENDING],
    });
    vi.mocked(hitlApprovalService.getMetrics).mockResolvedValue({
      success: true,
      data: SAMPLE_METRICS,
    });
    vi.mocked(hitlApprovalService.getHistory).mockResolvedValue({
      success: true,
      data: SAMPLE_HISTORY,
    });
  });

  it('renders pending approval inbox, action arguments, and handles approval decision', async () => {
    vi.mocked(hitlApprovalService.approveRequest).mockResolvedValue({
      success: true,
      data: { ...SAMPLE_PENDING, status: 'approved', approval_count: 1 },
    });

    render(<ApprovalInboxPage />);

    await waitFor(() => {
      expect(screen.getAllByText('Update Enterprise Security Policy summary to v8').length).toBeGreaterThan(0);
    });

    expect(screen.getByText(/pol-sec-2026:v8/)).toBeInTheDocument();
    expect(screen.getByText(/approval\.created/)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Reviewer comment'), {
      target: { value: 'Verified policy v8 evidence' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Approve' }));

    await waitFor(() => {
      expect(hitlApprovalService.approveRequest).toHaveBeenCalledWith(
        'apr_demo_101',
        'Verified policy v8 evidence'
      );
    });
  });

  it('handles rejection action from the detail panel', async () => {
    vi.mocked(hitlApprovalService.rejectRequest).mockResolvedValue({
      success: true,
      data: { ...SAMPLE_PENDING, status: 'rejected', rejection_count: 1 },
    });

    render(<ApprovalInboxPage />);

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Reject' })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Reject' }));

    await waitFor(() => {
      expect(hitlApprovalService.rejectRequest).toHaveBeenCalledWith('apr_demo_101', '');
    });
  });
});
