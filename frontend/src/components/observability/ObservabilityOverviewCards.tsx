import React from 'react';
import type { ObservabilityOverview } from '@/types/agentObservability';

interface Props {
  overview: ObservabilityOverview | null;
}

export const ObservabilityOverviewCards: React.FC<Props> = ({ overview }) => {
  const cards = [
    { label: 'Executions', value: overview?.total_executions ?? 0 },
    { label: 'Error Rate', value: `${(overview?.error_rate_percent ?? 0).toFixed(1)}%` },
    { label: 'p95 Latency', value: `${(overview?.p95_latency_ms ?? 0).toFixed(0)} ms` },
    { label: 'Retries', value: overview?.total_retries ?? 0 },
    { label: 'Tokens', value: overview?.total_tokens ?? 0 },
    { label: 'Active Alerts', value: overview?.active_alerts_count ?? 0 },
  ];

  return (
    <section
      aria-label="Observability Overview Metrics"
      className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6"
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
