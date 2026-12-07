import React, { useState } from 'react';
import { useAgentGovernance } from '@/hooks/useAgentGovernance';
import type { GovernanceDecisionStatus, GovernanceTargetType } from '@/types/agentGovernance';

const STATUS_BADGES: Record<string, string> = {
  pending: 'bg-slate-800 text-slate-200 border-slate-700',
  active: 'bg-emerald-950/60 text-emerald-300 border-emerald-700/60',
  restricted: 'bg-amber-950/60 text-amber-300 border-amber-700/60',
  suspended: 'bg-rose-950/70 text-rose-300 border-rose-700/60',
  blocked: 'bg-rose-950/70 text-rose-300 border-rose-700/60',
  low: 'bg-slate-800 text-slate-300 border-slate-700',
  moderate: 'bg-amber-950/60 text-amber-300 border-amber-700/60',
  high: 'bg-orange-950/60 text-orange-300 border-orange-700/60',
  critical: 'bg-rose-950/70 text-rose-300 border-rose-700/60',
  verified: 'bg-emerald-950/60 text-emerald-300 border-emerald-700/60',
  stale: 'bg-amber-950/60 text-amber-300 border-amber-700/60',
  rejected: 'bg-rose-950/70 text-rose-300 border-rose-700/60',
};

export const AgentGovernancePage: React.FC = () => {
  const {
    targets,
    selectedTargetId,
    setSelectedTargetId,
    profile,
    report,
    loading,
    busy,
    error,
    registerTarget,
    runAssessment,
    attachEvidence,
    createRisk,
    recordDecision,
    suspendDecision,
    generateReport,
  } = useAgentGovernance();

  const [targetType, setTargetType] = useState<GovernanceTargetType>('workflow');
  const [targetName, setTargetName] = useState('');
  const [externalRef, setExternalRef] = useState('');
  const [purpose, setPurpose] = useState('');
  const [autonomous, setAutonomous] = useState(true);
  const [externalPub, setExternalPub] = useState(true);

  const [sourceType, setSourceType] = useState('evaluation');
  const [sourceRecordId, setSourceRecordId] = useState('');
  const [requirementId, setRequirementId] = useState('GOV-REQ-002');

  const [riskTitle, setRiskTitle] = useState('');
  const [riskDesc, setRiskDesc] = useState('');
  const [likelihood, setLikelihood] = useState(4);
  const [impact, setImpact] = useState(3);

  const [decisionStatus, setDecisionStatus] =
    useState<GovernanceDecisionStatus>('conditionally_approved');
  const [rationale, setRationale] = useState('');
  const [conditionsText, setConditionsText] = useState('internal_only, require_human_publish_gate');

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!targetName.trim() || !externalRef.trim() || !purpose.trim()) return;
    await registerTarget({
      target_type: targetType,
      external_ref_id: externalRef.trim(),
      name: targetName.trim(),
      purpose: purpose.trim(),
      metadata: {
        autonomy_level: autonomous ? 'autonomous' : 'assisted',
        external_publishing: externalPub,
      },
    });
    setTargetName('');
    setExternalRef('');
    setPurpose('');
  };

  const handleAttachEvidence = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sourceRecordId.trim()) return;
    await attachEvidence({
      source_type: sourceType,
      source_record_id: sourceRecordId.trim(),
      requirement_id: requirementId,
    });
    setSourceRecordId('');
  };

  const handleCreateRisk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!riskTitle.trim() || !riskDesc.trim()) return;
    await createRisk({
      title: riskTitle.trim(),
      description: riskDesc.trim(),
      likelihood,
      impact,
    });
    setRiskTitle('');
    setRiskDesc('');
  };

  const handleDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rationale.trim()) return;
    const conditions = conditionsText
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    await recordDecision({
      status: decisionStatus,
      rationale: rationale.trim(),
      conditions: decisionStatus === 'conditionally_approved' ? conditions : [],
    });
    setRationale('');
  };

  const openHighRisks =
    profile?.risks.filter(
      (r) => r.status !== 'resolved' && (r.severity === 'high' || r.severity === 'critical')
    ).length ?? 0;
  const verifiedEvidenceCount =
    profile?.evidence.filter((ev) => ev.status === 'verified').length ?? 0;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-4 md:p-6 space-y-6">
      <header className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">
            Agent Governance, Compliance &amp; Risk
          </h1>
          <p className="text-sm text-slate-400">
            Auditable governance lifecycle linking versioned requirements, risk ownership,
            compliance evidence, and human deployment decisions.
          </p>
        </div>
        {profile && (
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => void runAssessment()}
              className="px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium text-white disabled:opacity-50"
            >
              Run Assessment
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => void generateReport()}
              className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-sm font-medium text-slate-100 disabled:opacity-50"
            >
              Generate Report
            </button>
          </div>
        )}
      </header>

      {error && (
        <div
          role="alert"
          className="rounded-lg border border-rose-700/60 bg-rose-950/40 px-4 py-3 text-sm text-rose-200"
        >
          {error}
        </div>
      )}

      {/* Summary KPI Strip */}
      <section aria-label="Governance summary metrics" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs uppercase tracking-wider text-slate-400">Governed Targets</div>
          <div className="mt-1 text-2xl font-semibold text-white">{targets.length}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs uppercase tracking-wider text-slate-400">Activation Status</div>
          <div className="mt-1 text-lg font-semibold text-white capitalize">
            {profile?.target.activation_status ?? 'none'}
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs uppercase tracking-wider text-slate-400">Open High/Critical Risks</div>
          <div className="mt-1 text-2xl font-semibold text-amber-300">{openHighRisks}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs uppercase tracking-wider text-slate-400">Verified Evidence</div>
          <div className="mt-1 text-2xl font-semibold text-emerald-300">{verifiedEvidenceCount}</div>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Target Registry + Registration */}
        <section className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <h2 className="text-base font-semibold text-white">Governed Targets</h2>
            {loading ? (
              <p className="text-sm text-slate-400">Loading governed targets...</p>
            ) : targets.length === 0 ? (
              <p className="text-sm text-slate-400">No targets registered yet.</p>
            ) : (
              <ul className="space-y-2">
                {targets.map((t) => (
                  <li key={t.target_id}>
                    <button
                      type="button"
                      onClick={() => setSelectedTargetId(t.target_id)}
                      className={`w-full text-left rounded-lg border p-3 transition ${
                        selectedTargetId === t.target_id
                          ? 'border-indigo-500 bg-indigo-950/30'
                          : 'border-slate-800 bg-slate-900 hover:border-slate-700'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-sm text-white truncate">{t.name}</span>
                        <span
                          className={`text-xs px-2 py-0.5 rounded border ${
                            STATUS_BADGES[t.activation_status] ?? STATUS_BADGES.pending
                          }`}
                        >
                          {t.activation_status}
                        </span>
                      </div>
                      <div className="mt-1 text-xs text-slate-400">
                        {t.target_type} · {t.external_ref_id}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <form
            onSubmit={handleRegister}
            className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3"
          >
            <h2 className="text-base font-semibold text-white">Register Governance Target</h2>
            <label className="block text-xs text-slate-300">
              Type
              <select
                value={targetType}
                onChange={(e) => setTargetType(e.target.value as GovernanceTargetType)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="workflow">Workflow</option>
                <option value="agent">Agent</option>
                <option value="tool">Tool</option>
              </select>
            </label>
            <label className="block text-xs text-slate-300">
              Target Name
              <input
                type="text"
                value={targetName}
                onChange={(e) => setTargetName(e.target.value)}
                placeholder="Autonomous Financial Analysis"
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </label>
            <label className="block text-xs text-slate-300">
              External Reference ID
              <input
                type="text"
                value={externalRef}
                onChange={(e) => setExternalRef(e.target.value)}
                placeholder="wf-fin-analysis-01"
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </label>
            <label className="block text-xs text-slate-300">
              Purpose
              <textarea
                rows={2}
                value={purpose}
                onChange={(e) => setPurpose(e.target.value)}
                placeholder="Summarize quarterly financials and draft reports."
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </label>
            <div className="flex items-center gap-4 text-xs text-slate-300">
              <label className="flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={autonomous}
                  onChange={(e) => setAutonomous(e.target.checked)}
                />
                Autonomous
              </label>
              <label className="flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={externalPub}
                  onChange={(e) => setExternalPub(e.target.checked)}
                />
                External Publishing
              </label>
            </div>
            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-2 text-sm font-medium text-white disabled:opacity-50"
            >
              Register Target
            </button>
          </form>
        </section>

        {/* Right 2 Columns: Assessment, Evidence, Risks, Decisions, Report */}
        <section className="lg:col-span-2 space-y-6">
          {profile ? (
            <>
              {/* Applicable Requirements & Latest Assessment */}
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-base font-semibold text-white">
                    {profile.target.name} — Applicable Requirements (
                    {profile.applicable_requirements.length})
                  </h2>
                  {profile.latest_assessment && (
                    <span className="text-xs px-2 py-1 rounded border border-slate-700 bg-slate-800 text-slate-200">
                      Assessment: {profile.latest_assessment.status} (v
                      {profile.latest_assessment.requirement_version})
                    </span>
                  )}
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  {profile.applicable_requirements.map((req) => {
                    const satisfied =
                      profile.latest_assessment?.satisfied_requirement_ids.includes(
                        req.requirement_id
                      ) ?? false;
                    return (
                      <div
                        key={req.requirement_id}
                        className="rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-indigo-300">{req.requirement_id}</span>
                          <span
                            className={`px-2 py-0.5 rounded border ${
                              satisfied
                                ? STATUS_BADGES.verified
                                : STATUS_BADGES[req.severity] ?? STATUS_BADGES.low
                            }`}
                          >
                            {satisfied ? 'satisfied' : `${req.severity} · missing`}
                          </span>
                        </div>
                        <div className="mt-1 font-medium text-slate-100">{req.title}</div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Risk Register */}
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-4">
                <h2 className="text-base font-semibold text-white">AI Risk Register</h2>
                {profile.risks.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-slate-800 text-slate-400">
                        <tr>
                          <th className="py-2 pr-3">Risk</th>
                          <th className="py-2 pr-3">Score (L×I)</th>
                          <th className="py-2 pr-3">Severity</th>
                          <th className="py-2">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/80">
                        {profile.risks.map((risk) => (
                          <tr key={risk.risk_id}>
                            <td className="py-2 pr-3 font-medium text-slate-100">{risk.title}</td>
                            <td className="py-2 pr-3 font-mono text-slate-300">
                              {risk.residual_score} ({risk.likelihood}×{risk.impact})
                            </td>
                            <td className="py-2 pr-3">
                              <span
                                className={`px-2 py-0.5 rounded border ${
                                  STATUS_BADGES[risk.severity] ?? STATUS_BADGES.low
                                }`}
                              >
                                {risk.severity}
                              </span>
                            </td>
                            <td className="py-2 text-slate-300">{risk.status}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-xs text-slate-400">No risks logged for this target.</p>
                )}

                <form onSubmit={handleCreateRisk} className="grid grid-cols-1 md:grid-cols-4 gap-2 pt-2 border-t border-slate-800">
                  <input
                    type="text"
                    value={riskTitle}
                    onChange={(e) => setRiskTitle(e.target.value)}
                    placeholder="Risk title (e.g. External publish hallucination)"
                    className="md:col-span-2 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
                  />
                  <input
                    type="number"
                    min={1}
                    max={5}
                    aria-label="Likelihood"
                    value={likelihood}
                    onChange={(e) => setLikelihood(Number(e.target.value))}
                    className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
                  />
                  <input
                    type="number"
                    min={1}
                    max={5}
                    aria-label="Impact"
                    value={impact}
                    onChange={(e) => setImpact(Number(e.target.value))}
                    className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
                  />
                  <input
                    type="text"
                    value={riskDesc}
                    onChange={(e) => setRiskDesc(e.target.value)}
                    placeholder="Risk description"
                    className="md:col-span-3 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
                  />
                  <button
                    type="submit"
                    disabled={busy}
                    className="rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Add Risk
                  </button>
                </form>
              </div>

              {/* Compliance Evidence & Human Decision */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
                  <h2 className="text-base font-semibold text-white">Compliance Evidence</h2>
                  <ul className="space-y-1.5 text-xs">
                    {profile.evidence.map((ev) => (
                      <li
                        key={ev.evidence_id}
                        className="flex items-center justify-between rounded border border-slate-800 bg-slate-950/60 px-2.5 py-1.5"
                      >
                        <span className="truncate">
                          {ev.requirement_id} · {ev.source_type} ({ev.source_record_id})
                        </span>
                        <span
                          className={`px-1.5 py-0.5 rounded border ${
                            STATUS_BADGES[ev.status] ?? STATUS_BADGES.pending
                          }`}
                        >
                          {ev.status}
                        </span>
                      </li>
                    ))}
                  </ul>
                  <form onSubmit={handleAttachEvidence} className="space-y-2 pt-2 border-t border-slate-800">
                    <select
                      value={sourceType}
                      onChange={(e) => setSourceType(e.target.value)}
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                    >
                      <option value="evaluation">Phase 4.13 Evaluation</option>
                      <option value="security_policy">Phase 4.15 Security Policy</option>
                      <option value="approval">Phase 4.12 Approval</option>
                      <option value="observability">Phase 4.14 Observability</option>
                    </select>
                    <input
                      type="text"
                      value={requirementId}
                      onChange={(e) => setRequirementId(e.target.value)}
                      placeholder="GOV-REQ-002"
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                    />
                    <input
                      type="text"
                      value={sourceRecordId}
                      onChange={(e) => setSourceRecordId(e.target.value)}
                      placeholder="Source record ID (e.g. eval_run_001)"
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                    />
                    <button
                      type="submit"
                      disabled={busy}
                      className="w-full rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 px-3 py-1.5 text-xs font-medium text-white"
                    >
                      Attach Evidence
                    </button>
                  </form>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="text-base font-semibold text-white">Governance Decision</h2>
                    {profile.latest_decision && profile.latest_decision.status !== 'suspended' && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() =>
                          void suspendDecision(
                            profile.latest_decision!.decision_id,
                            'Suspended by governance reviewer.'
                          )
                        }
                        className="rounded border border-rose-700/60 bg-rose-950/60 px-2 py-1 text-xs text-rose-200 hover:bg-rose-900/60"
                      >
                        Suspend Approval
                      </button>
                    )}
                  </div>
                  {profile.latest_decision && (
                    <div className="rounded border border-slate-800 bg-slate-950/60 p-2.5 text-xs space-y-1">
                      <div className="font-medium text-white">
                        Latest: {profile.latest_decision.status} (v
                        {profile.latest_decision.requirement_version})
                      </div>
                      <div className="text-slate-400">{profile.latest_decision.rationale}</div>
                    </div>
                  )}
                  <form onSubmit={handleDecision} className="space-y-2 pt-2 border-t border-slate-800">
                    <select
                      value={decisionStatus}
                      onChange={(e) =>
                        setDecisionStatus(e.target.value as GovernanceDecisionStatus)
                      }
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                    >
                      <option value="conditionally_approved">Conditionally Approved</option>
                      <option value="approved">Approved</option>
                      <option value="rejected">Rejected</option>
                    </select>
                    {decisionStatus === 'conditionally_approved' && (
                      <input
                        type="text"
                        value={conditionsText}
                        onChange={(e) => setConditionsText(e.target.value)}
                        placeholder="Conditions (comma-separated)"
                        className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                      />
                    )}
                    <textarea
                      rows={2}
                      value={rationale}
                      onChange={(e) => setRationale(e.target.value)}
                      placeholder="Reviewer rationale..."
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
                    />
                    <button
                      type="submit"
                      disabled={busy}
                      className="w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-1.5 text-xs font-medium text-white"
                    >
                      Record Decision
                    </button>
                  </form>
                </div>
              </div>

              {/* Traceable Report Preview */}
              {report && (
                <div className="rounded-xl border border-indigo-700/40 bg-slate-900/80 p-4 space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <h2 className="text-base font-semibold text-white">
                      Governance Report ({report.report_id})
                    </h2>
                    <span className="text-slate-400">
                      Req v{report.requirement_version} · {report.generated_at}
                    </span>
                  </div>
                  <div className="text-slate-300">
                    Evidence: {report.evidence_references.length} · Risks: {report.risks.length} ·
                    Decisions: {report.decisions.length} · Unresolved Gaps:{' '}
                    {report.unresolved_gaps.length}
                  </div>
                  <p className="italic text-slate-400">{report.disclaimer}</p>
                </div>
              )}
            </>
          ) : (
            <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-8 text-center text-sm text-slate-400">
              Select or register a governance target to inspect requirements, risks, compliance
              evidence, and deployment decisions.
            </div>
          )}
        </section>
      </div>
    </div>
  );
};
