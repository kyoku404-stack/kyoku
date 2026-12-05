import { useCallback, useEffect, useState } from 'react';
import { hitlApprovalService } from '@/services/hitlApprovalService';
import type {
  ApprovalAuditEventRecord,
  ApprovalMetrics,
  ApprovalRequestRecord,
  ApprovalStatus,
  RiskLevel,
} from '@/types/hitlApprovals';

export function useHitlApprovals() {
  const [approvals, setApprovals] = useState<ApprovalRequestRecord[]>([]);
  const [selectedApproval, setSelectedApproval] = useState<ApprovalRequestRecord | null>(null);
  const [history, setHistory] = useState<ApprovalAuditEventRecord[]>([]);
  const [metrics, setMetrics] = useState<ApprovalMetrics | null>(null);
  const [statusFilter, setStatusFilter] = useState<ApprovalStatus | ''>('');
  const [riskFilter, setRiskFilter] = useState<RiskLevel | ''>('');
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadHistory = useCallback(async (approvalId: string) => {
    try {
      const histRes = await hitlApprovalService.getHistory(approvalId);
      setHistory(histRes.data ?? []);
    } catch {
      setHistory([]);
    }
  }, []);

  const refresh = useCallback(
    async (selectId?: string) => {
      setLoading(true);
      setError(null);
      try {
        const [listRes, metricsRes] = await Promise.all([
          hitlApprovalService.listApprovals({
            status: statusFilter || undefined,
            risk_level: riskFilter || undefined,
            limit: 50,
          }),
          hitlApprovalService.getMetrics(),
        ]);
        const items = listRes.data ?? [];
        setApprovals(items);
        setMetrics(metricsRes.data ?? null);

        const targetId = selectId ?? selectedApproval?.approval_id;
        const nextSelected =
          (targetId ? items.find((i) => i.approval_id === targetId) : undefined) ?? items[0] ?? null;
        setSelectedApproval(nextSelected);
        if (nextSelected) {
          await loadHistory(nextSelected.approval_id);
        } else {
          setHistory([]);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load approvals.');
      } finally {
        setLoading(false);
      }
    },
    [statusFilter, riskFilter, selectedApproval?.approval_id, loadHistory]
  );

  useEffect(() => {
    void refresh();
  }, [statusFilter, riskFilter]); // eslint-disable-line react-hooks/exhaustive-deps

  const selectApproval = useCallback(
    async (item: ApprovalRequestRecord) => {
      setSelectedApproval(item);
      await loadHistory(item.approval_id);
    },
    [loadHistory]
  );

  const approve = useCallback(
    async (approvalId: string, comment?: string) => {
      setActionLoading(true);
      setError(null);
      setNotice(null);
      try {
        const res = await hitlApprovalService.approveRequest(approvalId, comment);
        setNotice(`Decision recorded: ${res.data.status}.`);
        await refresh(approvalId);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to approve request.');
      } finally {
        setActionLoading(false);
      }
    },
    [refresh]
  );

  const reject = useCallback(
    async (approvalId: string, comment?: string) => {
      setActionLoading(true);
      setError(null);
      setNotice(null);
      try {
        const res = await hitlApprovalService.rejectRequest(approvalId, comment);
        setNotice(`Request ${res.data.status}.`);
        await refresh(approvalId);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to reject request.');
      } finally {
        setActionLoading(false);
      }
    },
    [refresh]
  );

  const cancel = useCallback(
    async (approvalId: string, reason: string) => {
      setActionLoading(true);
      setError(null);
      setNotice(null);
      try {
        await hitlApprovalService.cancelRequest(approvalId, reason);
        setNotice('Approval request cancelled.');
        await refresh(approvalId);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to cancel request.');
      } finally {
        setActionLoading(false);
      }
    },
    [refresh]
  );

  return {
    approvals,
    selectedApproval,
    history,
    metrics,
    statusFilter,
    setStatusFilter,
    riskFilter,
    setRiskFilter,
    loading,
    actionLoading,
    error,
    notice,
    refresh,
    selectApproval,
    approve,
    reject,
    cancel,
  };
}
