import React, { useState } from 'react';
import { useAgentReleases } from '@/hooks/useAgentReleases';
import type { DeploymentStrategy } from '@/types/agentReleases';

const STATUS_BADGES: Record<string, string> = {
  draft: 'bg-slate-800 text-slate-300 border-slate-700',
  validated: 'bg-emerald-950/60 text-emerald-300 border-emerald-700/60',
  active: 'bg-emerald-950/60 text-emerald-300 border-emerald-700/60',
  deploying: 'bg-indigo-950/60 text-indigo-300 border-indigo-700/60',
  paused: 'bg-amber-950/60 text-amber-300 border-amber-700/60',
  failed: 'bg-rose-950/70 text-rose-300 border-rose-700/60',
  rolled_back: 'bg-rose-950/70 text-rose-300 border-rose-700/60',
};

export const AgentReleasesPage: React.FC = () => {
  const {
    releases,
    deployments,
    selectedDeploymentId,
    setSelectedDeploymentId,
    healthDetails,
    loading,
    busy,
    error,
    registerRelease,
    validateRelease,
    createDeployment,
    promote,
    pause,
    rollback,
  } = useAgentReleases();

  const [agentId, setAgentId] = useState('research-agent');
  const [version, setVersion] = useState('');
  const [promptText, setPromptText] = useState('');
  const [toolsText, setToolsText] = useState('knowledge.search@1.4.0');

  const [deployEnv, setDeployEnv] = useState('staging');
  const [deployReleaseId, setDeployReleaseId] = useState('');
  const [deployStrategy, setDeployStrategy] = useState<DeploymentStrategy>('canary');
  const [approvalId, setApprovalId] = useState('');

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!agentId.trim() || !version.trim() || !promptText.trim()) return;
    await registerRelease({
      agent_id: agentId.trim(),
      version: version.trim(),
      prompt_text: promptText.trim(),
      tool_versions: toolsText
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
    });
    setVersion('');
    setPromptText('');
  };

  const handleDeploy = async (e: React.FormEvent) => {
    e.preventDefault();
    const chosen = deployReleaseId || releases[0]?.release_id;
    if (!chosen) return;
    await createDeployment({
      target_id: agentId.trim() || 'research-agent',
      environment: deployEnv,
      release_id: chosen,
      strategy: deployStrategy,
      approval_id: approvalId.trim() || null,
    });
  };

  const validatedCount = releases.filter((r) => r.status === 'validated' || r.status === 'active').length;
  const activeCanaries = deployments.filter((d) => d.status === 'deploying').length;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-4 md:p-6 space-y-6">
      <header className="border-b border-slate-800 pb-4">
        <h1 className="text-2xl font-semibold tracking-tight text-white">
          Agent Deployment, Versioning &amp; Releases
        </h1>
        <p className="text-sm text-slate-400">
          Immutable release manifests, non-compensable validation gates, progressive canary
          rollouts, and safe pointer rollback.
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
        aria-label="Release summary metrics"
        className="grid grid-cols-1 sm:grid-cols-3 gap-4"
      >
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs uppercase tracking-wider text-slate-400">Immutable Releases</div>
          <div className="mt-1 text-2xl font-semibold text-white">{releases.length}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs uppercase tracking-wider text-slate-400">Validated Releases</div>
          <div className="mt-1 text-2xl font-semibold text-emerald-300">{validatedCount}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs uppercase tracking-wider text-slate-400">Active Canaries</div>
          <div className="mt-1 text-2xl font-semibold text-indigo-300">{activeCanaries}</div>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Immutable Releases & Registration */}
        <section className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <h2 className="text-base font-semibold text-white">Release Registry</h2>
            {loading ? (
              <p className="text-sm text-slate-400">Loading releases...</p>
            ) : releases.length === 0 ? (
              <p className="text-sm text-slate-400">No releases registered yet.</p>
            ) : (
              <ul className="space-y-2">
                {releases.map((rel) => (
                  <li
                    key={rel.release_id}
                    className="rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs space-y-1.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono font-semibold text-white">{rel.release_id}</span>
                      <span
                        className={`px-2 py-0.5 rounded border ${
                          STATUS_BADGES[rel.status] ?? STATUS_BADGES.draft
                        }`}
                      >
                        {rel.status}
                      </span>
                    </div>
                    <div className="text-slate-400 font-mono truncate">
                      digest: {rel.artifact_digest.slice(0, 16)}...
                    </div>
                    {rel.status === 'draft' && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void validateRelease(rel.release_id)}
                        className="rounded bg-indigo-600 hover:bg-indigo-500 px-2.5 py-1 text-xs font-medium text-white"
                      >
                        Run Validation Gates
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>

          <form
            onSubmit={handleRegister}
            className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2.5"
          >
            <h2 className="text-base font-semibold text-white">Register Immutable Release</h2>
            <input
              type="text"
              value={agentId}
              onChange={(e) => setAgentId(e.target.value)}
              placeholder="Agent ID (e.g. research-agent)"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
            />
            <input
              type="text"
              value={version}
              onChange={(e) => setVersion(e.target.value)}
              placeholder="Version (e.g. 1.1.0)"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
            />
            <textarea
              rows={2}
              value={promptText}
              onChange={(e) => setPromptText(e.target.value)}
              placeholder="Canonical prompt definition"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
            />
            <input
              type="text"
              value={toolsText}
              onChange={(e) => setToolsText(e.target.value)}
              placeholder="Tool versions (comma-separated)"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
            />
            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-2 text-xs font-medium text-white"
            >
              Register Release
            </button>
          </form>
        </section>

        {/* Right 2 Columns: Deployments, Canary Controls & Health History */}
        <section className="lg:col-span-2 space-y-4">
          <form
            onSubmit={handleDeploy}
            className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 grid grid-cols-1 md:grid-cols-5 gap-2 items-end"
          >
            <label className="text-xs text-slate-300">
              Release
              <select
                value={deployReleaseId}
                onChange={(e) => setDeployReleaseId(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
              >
                {releases.map((r) => (
                  <option key={r.release_id} value={r.release_id}>
                    {r.release_id} ({r.status})
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs text-slate-300">
              Environment
              <select
                value={deployEnv}
                onChange={(e) => setDeployEnv(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
              >
                <option value="development">Development</option>
                <option value="staging">Staging</option>
                <option value="production">Production</option>
              </select>
            </label>
            <label className="text-xs text-slate-300">
              Strategy
              <select
                value={deployStrategy}
                onChange={(e) => setDeployStrategy(e.target.value as DeploymentStrategy)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
              >
                <option value="canary">Canary</option>
                <option value="all_at_once">All at Once</option>
                <option value="manual">Manual</option>
              </select>
            </label>
            <label className="text-xs text-slate-300">
              Approval ID
              <input
                type="text"
                value={approvalId}
                onChange={(e) => setApprovalId(e.target.value)}
                placeholder="appr_prod_..."
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
              />
            </label>
            <button
              type="submit"
              disabled={busy || releases.length === 0}
              className="rounded-lg bg-emerald-600 hover:bg-emerald-500 px-3 py-2 text-xs font-medium text-white disabled:opacity-50"
            >
              Deploy Release
            </button>
          </form>

          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <h2 className="text-base font-semibold text-white">Environment Deployments</h2>
            {deployments.length === 0 ? (
              <p className="text-xs text-slate-400">No deployments created yet.</p>
            ) : (
              <ul className="space-y-2">
                {deployments.map((dep) => (
                  <li
                    key={dep.deployment_id}
                    className={`rounded-lg border p-3 text-xs space-y-2 ${
                      selectedDeploymentId === dep.deployment_id
                        ? 'border-indigo-500 bg-indigo-950/25'
                        : 'border-slate-800 bg-slate-950/60'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <button
                        type="button"
                        onClick={() => setSelectedDeploymentId(dep.deployment_id)}
                        className="font-mono font-semibold text-white hover:underline"
                      >
                        {dep.environment.toUpperCase()} · {dep.release_id} (rev {dep.revision})
                      </button>
                      <span
                        className={`px-2 py-0.5 rounded border ${
                          STATUS_BADGES[dep.status] ?? STATUS_BADGES.draft
                        }`}
                      >
                        {dep.status} · {dep.rollout_percentage}%
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {dep.rollout_percentage < 100 && dep.status !== 'rolled_back' && (
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => void promote(dep.deployment_id, dep.revision)}
                          className="rounded bg-indigo-600 hover:bg-indigo-500 px-2.5 py-1 text-white"
                        >
                          Promote Stage
                        </button>
                      )}
                      {dep.status === 'deploying' && (
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => void pause(dep.deployment_id, dep.revision)}
                          className="rounded bg-amber-600 hover:bg-amber-500 px-2.5 py-1 text-white"
                        >
                          Pause Rollout
                        </button>
                      )}
                      {dep.previous_release_id && dep.status !== 'rolled_back' && (
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => void rollback(dep.deployment_id, dep.revision)}
                          className="rounded bg-rose-700 hover:bg-rose-600 px-2.5 py-1 text-white"
                        >
                          Rollback to {dep.previous_release_id}
                        </button>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {healthDetails && (
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3 text-xs">
              <h2 className="text-base font-semibold text-white">
                Health &amp; Revision History — {healthDetails.deployment.deployment_id}
              </h2>
              {healthDetails.health_checks.length > 0 && (
                <div className="space-y-1">
                  {healthDetails.health_checks.map((hc) => (
                    <div
                      key={hc.health_id}
                      className="flex items-center justify-between rounded border border-slate-800 bg-slate-950/60 px-3 py-1.5"
                    >
                      <span>
                        citation_accuracy={(hc.citation_accuracy * 100).toFixed(0)}% · error_rate=
                        {(hc.error_rate * 100).toFixed(1)}% · n={hc.sample_size}
                        {hc.incident_id ? ` · incident=${hc.incident_id}` : ''}
                      </span>
                      <span className={hc.healthy ? 'text-emerald-300' : 'text-rose-300'}>
                        {hc.healthy ? 'healthy' : 'regression'}
                      </span>
                    </div>
                  ))}
                </div>
              )}
              <ul className="space-y-1">
                {healthDetails.revisions.map((rev) => (
                  <li
                    key={rev.rev_id}
                    className="rounded border border-slate-800 bg-slate-950/60 px-3 py-1.5 font-mono text-slate-300"
                  >
                    rev {rev.revision}: {rev.action} → {rev.release_id}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>
      </div>
    </div>
  );
};
