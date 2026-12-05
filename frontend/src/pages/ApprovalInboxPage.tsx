import React from 'react';
import { ApprovalDetailPanel } from '@/components/approvals/ApprovalDetailPanel';
import { ApprovalInboxList } from '@/components/approvals/ApprovalInboxList';
import { ApprovalMetricsBar } from '@/components/approvals/ApprovalMetricsBar';
import { useHitlApprovals } from '@/hooks/useHitlApprovals';

export const ApprovalInboxPage: React.FC = () => {
  const {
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
    selectApproval,
    approve,
    reject,
    cancel,
  } = useHitlApprovals();

  return (
    <main className="mx-auto max-w-7xl space-y-5 p-4 sm:p-6" aria-label="Human-in-the-Loop Approval Inbox">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
            Human-in-the-Loop Approval Inbox
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Review agent-proposed actions, verify evidence and canonical arguments, and authorize execution.
          </p>
        </div>
      </header>

      {error && (
        <div
          role="alert"
          className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-800 dark:bg-red-950/40 dark:text-red-200"
        >
          {error}
        </div>
      )}

      {notice && (
        <div
          role="status"
          className="rounded border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200"
        >
          {notice}
        </div>
      )}

      <ApprovalMetricsBar metrics={metrics} />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <ApprovalInboxList
            approvals={approvals}
            selectedId={selectedApproval?.approval_id}
            statusFilter={statusFilter}
            onStatusChange={setStatusFilter}
            riskFilter={riskFilter}
            onRiskChange={setRiskFilter}
            loading={loading}
            onSelect={(item) => void selectApproval(item)}
          />
        </div>
        <div className="lg:col-span-7">
          <ApprovalDetailPanel
            approval={selectedApproval}
            history={history}
            actionLoading={actionLoading}
            onApprove={approve}
            onReject={reject}
            onCancel={cancel}
          />
        </div>
      </div>
    </main>
  );
};

export default ApprovalInboxPage;
