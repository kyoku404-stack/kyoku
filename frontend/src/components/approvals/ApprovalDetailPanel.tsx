import React, { useState } from 'react';
import type { ApprovalAuditEventRecord, ApprovalRequestRecord } from '@/types/hitlApprovals';

interface Props {
  approval: ApprovalRequestRecord | null;
  history: ApprovalAuditEventRecord[];
  actionLoading: boolean;
  onApprove: (approvalId: string, comment?: string) => Promise<void>;
  onReject: (approvalId: string, comment?: string) => Promise<void>;
  onCancel: (approvalId: string, reason: string) => Promise<void>;
}

export const ApprovalDetailPanel: React.FC<Props> = ({
  approval,
  history,
  actionLoading,
  onApprove,
  onReject,
  onCancel,
}) => {
  const [comment, setComment] = useState('');

  if (!approval) {
    return (
      <section
        aria-label="Approval Request Details"
        className="rounded-lg border border-slate-200 bg-white p-6 text-center text-sm text-slate-500 shadow-sm dark:border-slate-800 dark:bg-slate-900"
      >
        Select an approval request to inspect its action arguments, evidence, and audit history.
      </section>
    );
  }

  const isPending = approval.status === 'pending';

  return (
    <section
      aria-label="Approval Request Details"
      className="space-y-4 rounded-lg border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
    >
      <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
        <div>
          <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
            {approval.action_summary}
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Action: <code className="font-mono">{approval.action_type}</code> · Requester:{' '}
            {approval.requester_id}
            {approval.workflow_execution_id ? ` · Workflow: ${approval.workflow_execution_id}` : ''}
          </p>
        </div>
        <span className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-semibold uppercase text-slate-800 dark:bg-slate-800 dark:text-slate-200">
          {approval.status}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
        <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-950">
          <span className="font-semibold text-slate-700 dark:text-slate-300">Reason</span>
          <p className="mt-1 text-slate-600 dark:text-slate-400">{approval.reason}</p>
        </div>
        <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-950">
          <span className="font-semibold text-slate-700 dark:text-slate-300">Governance & Quorum</span>
          <p className="mt-1 text-slate-600 dark:text-slate-400">
            Quorum: {approval.approval_count}/{approval.required_approvals} · Risk: {approval.risk_level} ·
            Policy: {approval.policy_version}
          </p>
          <p className="mt-0.5 text-slate-500">
            Expires: {new Date(approval.expires_at).toLocaleString()}
          </p>
        </div>
      </div>

      <div>
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Validated Action Arguments
        </h3>
        <pre className="mt-1 overflow-x-auto rounded bg-slate-950 p-3 text-xs text-slate-100">
          {JSON.stringify(approval.action_arguments, null, 2)}
        </pre>
        <p className="mt-1 truncate text-[11px] text-slate-500">
          Action Digest (SHA-256): <code className="font-mono">{approval.action_digest}</code>
        </p>
      </div>

      {approval.evidence_refs.length > 0 && (
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Evidence & Affected Resources
          </h3>
          <ul className="mt-1 list-disc pl-5 text-xs text-slate-700 dark:text-slate-300">
            {approval.evidence_refs.map((ref) => (
              <li key={ref}>{ref}</li>
            ))}
          </ul>
        </div>
      )}

      {isPending && (
        <div className="space-y-2 border-t border-slate-200 pt-3 dark:border-slate-800">
          <label className="block text-xs font-medium text-slate-700 dark:text-slate-300">
            Reviewer Comment (Optional)
            <input
              type="text"
              aria-label="Reviewer comment"
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="Document review rationale..."
              className="mt-1 w-full rounded border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-950"
            />
          </label>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={actionLoading}
              onClick={() => void onApprove(approval.approval_id, comment)}
              className="rounded bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              Approve
            </button>
            <button
              type="button"
              disabled={actionLoading}
              onClick={() => void onReject(approval.approval_id, comment)}
              className="rounded bg-red-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-red-700 disabled:opacity-50"
            >
              Reject
            </button>
            <button
              type="button"
              disabled={actionLoading}
              onClick={() =>
                void onCancel(approval.approval_id, comment || 'Cancelled from Approval Inbox.')
              }
              className="rounded border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              Cancel Request
            </button>
          </div>
        </div>
      )}

      <div className="border-t border-slate-200 pt-3 dark:border-slate-800">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Audit History ({history.length})
        </h3>
        <ul className="mt-2 space-y-1.5 text-xs">
          {history.map((ev) => (
            <li
              key={ev.event_id}
              className="flex flex-wrap items-center justify-between gap-2 rounded bg-slate-50 px-2.5 py-1.5 dark:bg-slate-950"
            >
              <span className="font-medium text-slate-800 dark:text-slate-200">
                {ev.action} <span className="text-slate-500">by {ev.actor_id}</span>
              </span>
              <span className="text-slate-500">{new Date(ev.created_at).toLocaleString()}</span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
};
