import React from 'react';
import type { ApprovalRequestRecord, ApprovalStatus, RiskLevel } from '@/types/hitlApprovals';

interface Props {
  approvals: ApprovalRequestRecord[];
  selectedId?: string;
  statusFilter: ApprovalStatus | '';
  onStatusChange: (status: ApprovalStatus | '') => void;
  riskFilter: RiskLevel | '';
  onRiskChange: (risk: RiskLevel | '') => void;
  loading: boolean;
  onSelect: (item: ApprovalRequestRecord) => void;
}

const RISK_BADGE: Record<RiskLevel, string> = {
  low: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200',
  medium: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  high: 'bg-orange-100 text-orange-800 dark:bg-orange-900/40 dark:text-orange-200',
  critical: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
};

export const ApprovalInboxList: React.FC<Props> = ({
  approvals,
  selectedId,
  statusFilter,
  onStatusChange,
  riskFilter,
  onRiskChange,
  loading,
  onSelect,
}) => {
  return (
    <section
      aria-label="Approval Requests Inbox"
      className="flex flex-col rounded-lg border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900"
    >
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 p-3 dark:border-slate-800">
        <label className="text-xs font-medium text-slate-600 dark:text-slate-300">
          Status
          <select
            aria-label="Filter approvals by status"
            value={statusFilter}
            onChange={(e) => onStatusChange(e.target.value as ApprovalStatus | '')}
            className="ml-2 rounded border border-slate-300 bg-white px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-950"
          >
            <option value="">All</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="executed">Executed</option>
            <option value="rejected">Rejected</option>
            <option value="expired">Expired</option>
            <option value="cancelled">Cancelled</option>
            <option value="invalidated">Invalidated</option>
          </select>
        </label>

        <label className="text-xs font-medium text-slate-600 dark:text-slate-300">
          Risk
          <select
            aria-label="Filter approvals by risk level"
            value={riskFilter}
            onChange={(e) => onRiskChange(e.target.value as RiskLevel | '')}
            className="ml-2 rounded border border-slate-300 bg-white px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-950"
          >
            <option value="">All</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>
        </label>
      </div>

      {loading ? (
        <div className="p-6 text-center text-sm text-slate-500">Loading approval requests...</div>
      ) : approvals.length === 0 ? (
        <div className="p-6 text-center text-sm text-slate-500">
          No approval requests match the current filter.
        </div>
      ) : (
        <ul role="listbox" aria-label="Approval items" className="divide-y divide-slate-200 dark:divide-slate-800">
          {approvals.map((item) => {
            const active = item.approval_id === selectedId;
            return (
              <li key={item.approval_id}>
                <button
                  type="button"
                  role="option"
                  aria-selected={active}
                  onClick={() => onSelect(item)}
                  className={`w-full p-3 text-left transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/60 ${
                    active ? 'bg-indigo-50/70 dark:bg-indigo-950/30' : ''
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                      {item.action_summary}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-medium uppercase ${
                        RISK_BADGE[item.risk_level]
                      }`}
                    >
                      {item.risk_level}
                    </span>
                  </div>
                  <div className="mt-1 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
                    <span>
                      {item.action_type} · {item.approval_id}
                    </span>
                    <span>
                      {item.status} ({item.approval_count}/{item.required_approvals})
                    </span>
                  </div>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
};
