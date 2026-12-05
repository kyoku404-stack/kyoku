import React from 'react';
import type { ApprovalMetrics } from '@/types/hitlApprovals';

interface Props {
  metrics: ApprovalMetrics | null;
}

export const ApprovalMetricsBar: React.FC<Props> = ({ metrics }) => {
  const cards = [
    { label: 'Pending', value: metrics?.pending_count ?? 0 },
    { label: 'Approved', value: metrics?.approved_count ?? 0 },
    { label: 'Executed', value: metrics?.executed_count ?? 0 },
    {
      label: 'Rejected / Expired',
      value: (metrics?.rejected_count ?? 0) + (metrics?.expired_count ?? 0),
    },
    {
      label: 'Avg Decision Latency',
      value: `${(metrics?.avg_decision_latency_seconds ?? 0).toFixed(1)}s`,
    },
  ];

  return (
    <section
      aria-label="Approval Metrics Summary"
      className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5"
    >
      {cards.map((card) => (
        <div
          key={card.label}
          className="rounded-lg border border-slate-200 bg-white p-3 shadow-sm dark:border-slate-800 dark:bg-slate-900"
        >
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{card.label}</p>
          <p className="mt-1 text-xl font-semibold text-slate-900 dark:text-slate-100">{card.value}</p>
        </div>
      ))}
    </section>
  );
};
