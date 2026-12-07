import { useCallback, useEffect, useState } from 'react';
import { agentReleaseService } from '@/services/agentReleaseService';
import type {
  AgentReleaseManifest,
  Deployment,
  DeploymentHealthDetails,
  DeploymentStrategy,
} from '@/types/agentReleases';

export function useAgentReleases() {
  const [releases, setReleases] = useState<AgentReleaseManifest[]>([]);
  const [deployments, setDeployments] = useState<Deployment[]>([]);
  const [selectedDeploymentId, setSelectedDeploymentId] = useState<string | null>(null);
  const [healthDetails, setHealthDetails] = useState<DeploymentHealthDetails | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [relRes, depRes] = await Promise.all([
        agentReleaseService.listReleases(),
        agentReleaseService.listDeployments(),
      ]);
      setReleases(relRes.data);
      setDeployments(depRes.data);
      if (depRes.data.length > 0 && !selectedDeploymentId) {
        setSelectedDeploymentId(depRes.data[0].deployment_id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load releases & deployments.');
    } finally {
      setLoading(false);
    }
  }, [selectedDeploymentId]);

  const loadHealth = useCallback(async (deploymentId: string) => {
    setError(null);
    try {
      const res = await agentReleaseService.getDeploymentHealth(deploymentId);
      setHealthDetails(res.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load deployment health.');
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (selectedDeploymentId) {
      void loadHealth(selectedDeploymentId);
    }
  }, [selectedDeploymentId, loadHealth]);

  const registerRelease = async (payload: {
    agent_id: string;
    version: string;
    prompt_text: string;
    tool_versions: string[];
  }) => {
    setBusy(true);
    setError(null);
    try {
      await agentReleaseService.registerRelease({
        ...payload,
        config: { temperature: 0.1 },
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to register release.');
    } finally {
      setBusy(false);
    }
  };

  const validateRelease = async (releaseId: string) => {
    setBusy(true);
    setError(null);
    try {
      await agentReleaseService.validateRelease(releaseId, {
        evaluation_score: 0.94,
        security_passed: true,
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to validate release.');
    } finally {
      setBusy(false);
    }
  };

  const createDeployment = async (payload: {
    target_id: string;
    environment: string;
    release_id: string;
    strategy: DeploymentStrategy;
    previous_release_id?: string | null;
    approval_id?: string | null;
  }) => {
    setBusy(true);
    setError(null);
    try {
      const res = await agentReleaseService.createDeployment(payload);
      setSelectedDeploymentId(res.data.deployment_id);
      await loadAll();
      await loadHealth(res.data.deployment_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create deployment.');
    } finally {
      setBusy(false);
    }
  };

  const promote = async (deploymentId: string, revision: number) => {
    setBusy(true);
    setError(null);
    try {
      await agentReleaseService.promoteDeployment(deploymentId, revision);
      await loadAll();
      await loadHealth(deploymentId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to promote deployment.');
    } finally {
      setBusy(false);
    }
  };

  const pause = async (deploymentId: string, revision: number) => {
    setBusy(true);
    setError(null);
    try {
      await agentReleaseService.pauseDeployment(deploymentId, revision);
      await loadAll();
      await loadHealth(deploymentId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to pause deployment.');
    } finally {
      setBusy(false);
    }
  };

  const rollback = async (deploymentId: string, revision: number) => {
    setBusy(true);
    setError(null);
    try {
      await agentReleaseService.rollbackDeployment(deploymentId, revision);
      await loadAll();
      await loadHealth(deploymentId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to roll back deployment.');
    } finally {
      setBusy(false);
    }
  };

  return {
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
  };
}
