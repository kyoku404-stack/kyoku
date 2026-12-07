import React from 'react';
import type {
  AlertRecord,
  ExecutionDiagnosticRecord,
  StructuredLogEvent,
  TraceRecord,
} from '@/types/agentObservability';

interface Props {
  execution: ExecutionDiagnosticRecord | null;
  trace: TraceRecord | null;
  events: StructuredLogEvent[];
  alerts: AlertRecord[];
}

export const TraceAndEventsInspector: React.FC<Props> = ({
  execution,
  trace,
  events,
  alerts,
}) => {
  return (
    <div className="space-y-4">
      <section
        aria-label="Active Operational Alerts"
        className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
      >
        <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
          Operational Alerts ({alerts.length})
        </h2>
        {alerts.length === 0 ? (
          <p className="mt-2 text-xs text-slate-500">No active operational alerts.</p>
        ) : (
          <ul className="mt-2 space-y-2 text-xs">
            {alerts.map((a) => (
              <li
                key={a.alert_id}
                className="rounded border border-amber-200 bg-amber-50/70 p-2.5 dark:border-amber-900 dark:bg-amber-950/30"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-slate-900 dark:text-slate-100">{a.title}</span>
                  <span className="uppercase text-amber-800 dark:text-amber-200">
                    {a.severity} (x{a.occurrence_count})
                  </span>
                </div>
                <p className="mt-1 text-slate-700 dark:text-slate-300">{a.message}</p>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section
        aria-label="Distributed Trace & Correlated Logs"
        className="space-y-4 rounded-lg border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
      >
        {!execution ? (
          <p className="text-sm text-slate-500">Select an execution to inspect trace spans and correlated logs.</p>
        ) : (
          <>
            <div>
              <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                Trace Explorer — <code className="font-mono">{execution.trace_id}</code>
              </h2>
              <p className="text-xs text-slate-500">
                Execution: {execution.execution_id} · Outcome: {execution.outcome} · Duration:{' '}
                {execution.duration_ms}ms
              </p>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Trace Spans ({trace?.spans.length ?? 0})
              </h3>
              <ul className="mt-2 space-y-1.5 text-xs">
                {(trace?.spans ?? []).map((s) => (
                  <li
                    key={s.span_id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded bg-slate-50 px-2.5 py-1.5 dark:bg-slate-950"
                  >
                    <span>
                      <span className="font-semibold">{s.operation}</span>{' '}
                      <span className="text-slate-500">({s.component})</span>
                    </span>
                    <span className="text-slate-600 dark:text-slate-300">
                      {s.status} · {s.duration_ms}ms
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Correlated Structured Logs ({events.length})
              </h3>
              <ul className="mt-2 space-y-1.5 text-xs">
                {events.map((ev) => (
                  <li
                    key={ev.log_id}
                    className="rounded bg-slate-50 px-2.5 py-1.5 dark:bg-slate-950"
                  >
                    <span className="font-semibold">[{ev.severity}]</span> {ev.event_name}
                    {ev.error_code ? ` · ${ev.error_code}` : ''}
                  </li>
                ))}
              </ul>
            </div>
          </>
        )}
      </section>
    </div>
  );
};
