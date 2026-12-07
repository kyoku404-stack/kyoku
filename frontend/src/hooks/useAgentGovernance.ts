import { useCallback, useEffect, useState } from 'react';
import { agentGovernanceService } from '@/services/agentGovernanceService';
import type {
  GovernanceDecisionStatus,
  GovernanceReport,
  GovernanceTarget,
  GovernanceTargetProfile,
  GovernanceTargetType,
} from '@/types/agentGovernance';

export function useAgentGovernance() {
  const [targets, setTargets] = useState<GovernanceTarget[]>([]);
  const [selectedTargetId, setSelectedTargetId] = useState<string | null>(null);
  const [profile, setProfile] = useState<GovernanceTargetProfile | null>(null);
  const [report, setReport] = useState<GovernanceReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadTargets = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await agentGovernanceService.listTargets();
      setTargets(res.data);
      if (res.data.length > 0 && !selectedTargetId) {
        setSelectedTargetId(res.data[0].target_id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load governance targets.');
    } finally {
      setLoading(false);
    }
  }, [selectedTargetId]);

  const loadProfile = useCallback(async (targetId: string) => {
    setError(null);
    try {
      const res = await agentGovernanceService.getTargetProfile(targetId);
      setProfile(res.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load target governance profile.');
    }
  }, []);

  useEffect(() => {
    void loadTargets();
  }, [loadTargets]);

  useEffect(() => {
    if (selectedTargetId) {
      void loadProfile(selectedTargetId);
    }
  }, [selectedTargetId, loadProfile]);

  const registerTarget = async (payload: {
    target_type: GovernanceTargetType;
    external_ref_id: string;
    name: string;
    purpose: string;
    metadata?: Record<string, unknown>;
  }) => {
    setBusy(true);
    setError(null);
    try {
      const res = await agentGovernanceService.registerTarget(payload);
      setSelectedTargetId(res.data.target_id);
      await loadTargets();
      await loadProfile(res.data.target_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to register governance target.');
    } finally {
      setBusy(false);
    }
  };

  const runAssessment = async () => {
    if (!selectedTargetId) return;
    setBusy(true);
    setError(null);
    try {
      await agentGovernanceService.runAssessment(selectedTargetId);
      await loadProfile(selectedTargetId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to run governance assessment.');
    } finally {
      setBusy(false);
    }
  };

  const attachEvidence = async (payload: {
    source_type: string;
    source_record_id: string;
    requirement_id: string;
  }) => {
    if (!selectedTargetId) return;
    setBusy(true);
    setError(null);
    try {
      await agentGovernanceService.attachEvidence({
        target_id: selectedTargetId,
        ...payload,
      });
      await loadProfile(selectedTargetId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to attach compliance evidence.');
    } finally {
      setBusy(false);
    }
  };

  const createRisk = async (payload: {
    title: string;
    description: string;
    likelihood: number;
    impact: number;
  }) => {
    if (!profile) return;
    setBusy(true);
    setError(null);
    try {
      await agentGovernanceService.createRisk({
        target_type: profile.target.target_type,
        target_id: profile.target.target_id,
        ...payload,
      });
      await loadProfile(profile.target.target_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create risk record.');
    } finally {
      setBusy(false);
    }
  };

  const recordDecision = async (payload: {
    status: GovernanceDecisionStatus;
    rationale: string;
    conditions?: string[];
  }) => {
    if (!selectedTargetId) return;
    setBusy(true);
    setError(null);
    try {
      await agentGovernanceService.recordDecision({
        target_id: selectedTargetId,
        ...payload,
      });
      await loadTargets();
      await loadProfile(selectedTargetId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to record governance decision.');
    } finally {
      setBusy(false);
    }
  };

  const suspendDecision = async (decisionId: string, rationale: string) => {
    if (!selectedTargetId) return;
    setBusy(true);
    setError(null);
    try {
      await agentGovernanceService.suspendDecision(decisionId, rationale);
      await loadTargets();
      await loadProfile(selectedTargetId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to suspend governance decision.');
    } finally {
      setBusy(false);
    }
  };

  const generateReport = async () => {
    if (!selectedTargetId) return;
    setBusy(true);
    setError(null);
    try {
      const res = await agentGovernanceService.generateReport(selectedTargetId);
      setReport(res.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate governance report.');
    } finally {
      setBusy(false);
    }
  };

  return {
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
  };
}
