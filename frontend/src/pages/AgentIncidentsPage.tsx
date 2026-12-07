import React, { useState } from 'react';
import { useAgentIncidents } from '@/hooks/useAgentIncidents';

const SEVERITY_BADGES: Record<string, string> = {
  low: 'bg-slate-800 text-slate-300 border-slate-700',
  medium: 'bg-amber-950/60 text-amber-300 border-amber-700/60',
  high: 'bg-orange-950/60 text-orange-300 border-orange-700/60',
  critical: 'bg-rose-950/70 text-rose-300 border-rose-700/60',
};

export const AgentIncidentsPage: React.FC = () => {
  const {
    incidents,
    selectedIncidentId,
    setSelectedIncidentId,
    details,
    timeline,
    loading,
    busy,
    error,
    ingestSignal,
    contain,
    recover,
    resolve,
    close,
  } = useAgentIncidents();

  const [source, setSource] = useState('observability');
  const [signalType, setSignalType] = useState('connector_error_rate_high');
  const [resourceType, setResourceType] = useState('connector');
  const [resourceId, setResourceId] = useState('');

  const [containAction, setContainAction] = useState('pause_workflow');
  const [containTargetId, setContainTargetId] = useState('wf-research-01');
  const [recoverAction, setRecoverAction] = useState('health_check_connector');
  const [recoverTargetId, setRecoverTargetId] = useState('conn-rag-01');
  const [verificationSummary, setVerificationSummary] = useState(
    'Connector health probe succeeded and workflow resumed cleanly.'
  );
  const [rootCause, setRootCause] = useState('');
  const [impactSummary, setImpactSummary] = useState('');
  const [correctiveText, setCorrectiveText] = useState('');

  const handleIngest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resourceId.trim()) return;
    await ingestSignal({
      source,
      signal_type: signalType,
      resource_type: resourceType,
      resource_id: resourceId.trim(),
    });
    setResourceId('');
  };

  const handleClose = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rootCause.trim() || !impactSummary.trim()) return;
    await close({
      root_cause: rootCause.trim(),
      impact_summary: impactSummary.trim(),
      corrective_actions: correctiveText
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
    });
    setRootCause('');
    setImpactSummary('');
    setCorrectiveText('');
  };

  const openCount = incidents.filter((i) => i.status !== 'closed' && i.status !== 'resolved').length;
  const criticalCount = incidents.filter((i) => i.severity === 'critical').length;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-4 md:p-6 space-y-6">
      <header className="border-b border-slate-800 pb-4">
        <h1 className="text-2xl font-semibold tracking-tight text-white">
          Agent Incident Management &amp; Recovery
        </h1>
        <p className="text-sm text-slate-400">
          Detect operational &amp; security incidents, apply authorized containment, execute
          idempotent recovery, verify health, and record postmortems.
        </p>
      </header>

      {error && (
        <div
          role="alert"
          className="rounded-lg border border-rose-700/60 bg-rose-950/40 px-4 py-3 text-sm text-rose-200"
        >
          {error}
        </div>
      )}

      <section
        aria-label="Incident summary metrics"
        className="grid grid-cols-1 sm:grid-cols-3 gap-4"
      >
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs uppercase tracking-wider text-slate-400">Total Incidents</div>
          <div className="mt-1 text-2xl font-semibold text-white">{incidents.length}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs uppercase tracking-wider text-slate-400">Active Incidents</div>
          <div className="mt-1 text-2xl font-semibold text-amber-300">{openCount}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs uppercase tracking-wider text-slate-400">Critical Severity</div>
          <div className="mt-1 text-2xl font-semibold text-rose-300">{criticalCount}</div>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <h2 className="text-base font-semibold text-white">Incident Queue</h2>
            {loading ? (
              <p className="text-sm text-slate-400">Loading incidents...</p>
            ) : incidents.length === 0 ? (
              <p className="text-sm text-slate-400">No incidents reported.</p>
            ) : (
              <ul className="space-y-2">
                {incidents.map((inc) => (
                  <li key={inc.incident_id}>
                    <button
                      type="button"
                      onClick={() => setSelectedIncidentId(inc.incident_id)}
                      className={`w-full text-left rounded-lg border p-3 transition ${
                        selectedIncidentId === inc.incident_id
                          ? 'border-indigo-500 bg-indigo-950/30'
                          : 'border-slate-800 bg-slate-900 hover:border-slate-700'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-sm text-white truncate">{inc.title}</span>
                        <span
                          className={`text-xs px-2 py-0.5 rounded border ${
                            SEVERITY_BADGES[inc.severity] ?? SEVERITY_BADGES.low
                          }`}
                        >
                          {inc.severity}
                        </span>
                      </div>
                      <div className="mt-1 text-xs text-slate-400">
                        {inc.status} · signals: {inc.signal_count}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <form
            onSubmit={handleIngest}
            className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3"
          >
            <h2 className="text-base font-semibold text-white">Ingest Incident Signal</h2>
            <select
              aria-label="Signal Source"
              value={source}
              onChange={(e) => setSource(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            >
              <option value="observability">Phase 4.14 Observability</option>
              <option value="security">Phase 4.15 Security</option>
              <option value="evaluation">Phase 4.13 Evaluation</option>
            </select>
            <input
              type="text"
              value={signalType}
              onChange={(e) => setSignalType(e.target.value)}
              placeholder="Signal type (e.g. connector_error_rate_high)"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                value={resourceType}
                onChange={(e) => setResourceType(e.target.value)}
                placeholder="Resource type"
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
              <input
                type="text"
                value={resourceId}
                onChange={(e) => setResourceId(e.target.value)}
                placeholder="Resource ID"
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-2 text-xs font-medium text-white"
            >
              Ingest Signal
            </button>
          </form>
        </section>

        <section className="lg:col-span-2 space-y-4">
          {details ? (
            <>
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-lg font-semibold text-white">{details.incident.title}</h2>
                  <span className="text-xs px-2 py-1 rounded border border-slate-700 bg-slate-800 text-slate-200 uppercase">
                    {details.incident.status}
                  </span>
                </div>
                <p className="text-xs text-slate-300">{details.incident.description}</p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
                  <h3 className="text-sm font-semibold text-white">Containment Action</h3>
                  <select
                    aria-label="Containment Action"
                    value={containAction}
                    onChange={(e) => setContainAction(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                  >
                    <option value="pause_workflow">Pause Workflow</option>
                    <option value="cancel_execution">Cancel Execution</option>
                    <option value="disable_tool">Disable Tool</option>
                    <option value="quarantine_connector">Quarantine Connector</option>
                  </select>
                  <input
                    type="text"
                    value={containTargetId}
                    onChange={(e) => setContainTargetId(e.target.value)}
                    placeholder="Target ID"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                  />
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      void contain({
                        action_type: containAction,
                        target_type: 'workflow',
                        target_id: containTargetId,
                      })
                    }
                    className="w-full rounded-lg bg-amber-600 hover:bg-amber-500 px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Execute Containment
                  </button>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
                  <h3 className="text-sm font-semibold text-white">Recovery Action</h3>
                  <select
                    aria-label="Recovery Action"
                    value={recoverAction}
                    onChange={(e) => setRecoverAction(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                  >
                    <option value="health_check_connector">Connector Health Check</option>
                    <option value="retry_execution">Retry Execution</option>
                    <option value="resume_workflow">Resume Workflow</option>
                  </select>
                  <input
                    type="text"
                    value={recoverTargetId}
                    onChange={(e) => setRecoverTargetId(e.target.value)}
                    placeholder="Target ID"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                  />
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      void recover({
                        action_type: recoverAction,
                        target_type: 'connector',
                        target_id: recoverTargetId,
                      })
                    }
                    className="w-full rounded-lg bg-emerald-600 hover:bg-emerald-500 px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Execute Recovery
                  </button>
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
                <h3 className="text-sm font-semibold text-white">Verify &amp; Resolve</h3>
                <div className="flex flex-col sm:flex-row gap-2">
                  <input
                    type="text"
                    value={verificationSummary}
                    onChange={(e) => setVerificationSummary(e.target.value)}
                    className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
                  />
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void resolve(verificationSummary)}
                    className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-1.5 text-xs font-medium text-white"
                  >
                    Verify &amp; Resolve
                  </button>
                </div>
              </div>

              {details.incident.status === 'resolved' && (
                <form
                  onSubmit={handleClose}
                  className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2"
                >
                  <h3 className="text-sm font-semibold text-white">Post-Incident Review &amp; Close</h3>
                  <input
                    type="text"
                    value={rootCause}
                    onChange={(e) => setRootCause(e.target.value)}
                    placeholder="Root cause"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
                  />
                  <input
                    type="text"
                    value={impactSummary}
                    onChange={(e) => setImpactSummary(e.target.value)}
                    placeholder="Impact summary"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
                  />
                  <input
                    type="text"
                    value={correctiveText}
                    onChange={(e) => setCorrectiveText(e.target.value)}
                    placeholder="Corrective actions (comma-separated)"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
                  />
                  <button
                    type="submit"
                    disabled={busy}
                    className="rounded-lg bg-slate-700 hover:bg-slate-600 px-4 py-1.5 text-xs font-medium text-white"
                  >
                    Record Postmortem &amp; Close
                  </button>
                </form>
              )}

              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2">
                <h3 className="text-sm font-semibold text-white">Incident Timeline</h3>
                <ul className="space-y-1.5 text-xs">
                  {timeline.map((ev) => (
                    <li
                      key={ev.event_id}
                      className="rounded border border-slate-800 bg-slate-950/60 px-3 py-2"
                    >
                      <span className="font-mono text-indigo-300">{ev.event_type}</span> ·{' '}
                      <span className="text-slate-200">{ev.summary}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </>
          ) : (
            <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-8 text-center text-sm text-slate-400">
              Select or ingest an incident signal to manage containment, recovery, and postmortems.
            </div>
          )}
        </section>
      </div>
    </div>
  );
};
