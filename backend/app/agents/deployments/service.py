"""Deployment Controller & Service coordinating validation, promotion, rollout & rollback."""

from __future__ import annotations

from typing import Any

from backend.app.agents.deployments.health_checks import evaluate_release_health
from backend.app.agents.deployments.models import (
    Deployment,
    DeploymentHealthSnapshot,
    DeploymentRevision,
    DeploymentStrategy,
    ExecutionPinningMetadata,
)
from backend.app.agents.deployments.repository import SqlAlchemyDeploymentRepository
from backend.app.agents.deployments.rollback import validate_rollback_target
from backend.app.agents.deployments.rollout import (
    initial_rollout_percentage,
    next_rollout_percentage,
)
from backend.app.agents.deployments.routing import (
    pin_execution_metadata,
    route_execution_release,
)
from backend.app.agents.errors import (
    DeploymentApprovalRequiredError,
    ReleaseValidationFailedError,
)
from backend.app.agents.release_validation.pipeline import ReleaseValidationPipeline
from backend.app.agents.release_validation.results import ReleaseValidationResult
from backend.app.agents.releases.contracts import AgentReleaseManifest
from backend.app.agents.releases.manifest import build_release_manifest
from backend.app.agents.releases.repository import SqlAlchemyReleaseRepository
from sqlalchemy.ext.asyncio import AsyncSession


class DeploymentService:
    """Orchestrates immutable releases, validation gates, deployments, canary rollouts & rollbacks."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._rel_repo = SqlAlchemyReleaseRepository(session)
        self._dep_repo = SqlAlchemyDeploymentRepository(session)
        self._pipeline = ReleaseValidationPipeline()

    async def register_release(
        self,
        *,
        tenant_id: str,
        agent_id: str,
        version: str,
        prompt_text: str,
        config: dict[str, Any],
        tool_versions: list[str],
        workflow_version: str | None,
        created_by: str,
        model_provider: str = "openai",
        model_name: str = "gpt-4o",
        required_permissions: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AgentReleaseManifest:
        manifest = build_release_manifest(
            tenant_id=tenant_id,
            agent_id=agent_id,
            version=version,
            prompt_text=prompt_text,
            config=config,
            tool_versions=tool_versions,
            workflow_version=workflow_version,
            created_by=created_by,
            model_provider=model_provider,
            model_name=model_name,
            required_permissions=required_permissions or (),
            metadata=metadata,
        )
        return await self._rel_repo.register_release(manifest, actor_id=created_by)

    async def list_releases(
        self, *, tenant_id: str, agent_id: str | None = None
    ) -> list[AgentReleaseManifest]:
        return await self._rel_repo.list_releases(tenant_id=tenant_id, agent_id=agent_id)

    async def get_release(self, *, tenant_id: str, release_id: str) -> AgentReleaseManifest:
        return await self._rel_repo.get_release(tenant_id=tenant_id, release_id=release_id)

    async def validate_release(
        self,
        *,
        tenant_id: str,
        release_id: str,
        actor_id: str,
        evaluation_run_id: str | None = None,
        unit_tests_passed: bool = True,
        evaluation_score: float = 0.92,
        evaluation_passed: bool = True,
        security_passed: bool = True,
        governance_passed: bool = True,
    ) -> ReleaseValidationResult:
        await self._rel_repo.get_release(tenant_id=tenant_id, release_id=release_id)
        result = self._pipeline.validate(
            release_id=release_id,
            evaluation_run_id=evaluation_run_id,
            unit_tests_passed=unit_tests_passed,
            evaluation_score=evaluation_score,
            evaluation_passed=evaluation_passed,
            security_passed=security_passed,
            governance_passed=governance_passed,
        )
        return await self._rel_repo.save_validation_result(
            tenant_id=tenant_id, result=result, actor_id=actor_id
        )

    async def get_validation(
        self, *, tenant_id: str, release_id: str
    ) -> ReleaseValidationResult | None:
        return await self._rel_repo.get_latest_validation(
            tenant_id=tenant_id, release_id=release_id
        )

    async def create_deployment(
        self,
        *,
        tenant_id: str,
        target_id: str,
        environment: str,
        release_id: str,
        strategy: DeploymentStrategy = "canary",
        previous_release_id: str | None = None,
        approval_id: str | None = None,
        actor_id: str,
    ) -> Deployment:
        await self._rel_repo.get_release(tenant_id=tenant_id, release_id=release_id)
        validation = await self._rel_repo.get_latest_validation(
            tenant_id=tenant_id, release_id=release_id
        )
        if environment in {"staging", "production"} and (
            validation is None or validation.status != "passed"
        ):
                raise ReleaseValidationFailedError(
                    release_id,
                    failed_checks=list(validation.checks_failed)
                    if validation
                    else ["validation_required"],
                )
        if environment == "production" and not approval_id:
            raise DeploymentApprovalRequiredError("pending", "production_deploy")

        pct = initial_rollout_percentage(strategy)
        status = "active" if pct == 100 else "deploying"
        dep = await self._dep_repo.create_deployment(
            tenant_id=tenant_id,
            target_id=target_id,
            environment=environment,
            release_id=release_id,
            previous_release_id=previous_release_id,
            status=status,
            strategy=strategy,
            rollout_percentage=pct,
            approval_id=approval_id,
            actor_id=actor_id,
        )
        await self._rel_repo.record_audit(
            tenant_id=tenant_id,
            entity_type="deployment",
            entity_id=dep.deployment_id,
            action="deployment_created",
            actor_id=actor_id,
            details={"environment": environment, "release_id": release_id, "rollout_pct": pct},
        )
        return dep

    async def list_deployments(
        self, *, tenant_id: str, environment: str | None = None
    ) -> list[Deployment]:
        return await self._dep_repo.list_deployments(
            tenant_id=tenant_id, environment=environment
        )

    async def get_deployment(self, *, tenant_id: str, deployment_id: str) -> Deployment:
        return await self._dep_repo.get_deployment(
            tenant_id=tenant_id, deployment_id=deployment_id
        )

    async def promote_deployment(
        self,
        *,
        tenant_id: str,
        deployment_id: str,
        actor_id: str,
        expected_revision: int | None = None,
        approval_id: str | None = None,
    ) -> Deployment:
        dep = await self._dep_repo.get_deployment(
            tenant_id=tenant_id, deployment_id=deployment_id
        )
        if dep.environment == "production" and not (approval_id or dep.approval_id):
            raise DeploymentApprovalRequiredError(deployment_id, "promote")
        next_pct = next_rollout_percentage(dep.rollout_percentage, dep.strategy)
        new_status = "active" if next_pct >= 100 else "deploying"
        return await self._dep_repo.mutate_deployment(
            tenant_id=tenant_id,
            deployment_id=deployment_id,
            expected_revision=expected_revision,
            new_status=new_status,
            new_rollout_percentage=next_pct,
            action=f"promoted_{next_pct}pct",
            actor_id=actor_id,
            approval_id=approval_id,
        )

    async def pause_deployment(
        self,
        *,
        tenant_id: str,
        deployment_id: str,
        actor_id: str,
        expected_revision: int | None = None,
    ) -> Deployment:
        dep = await self._dep_repo.get_deployment(
            tenant_id=tenant_id, deployment_id=deployment_id
        )
        return await self._dep_repo.mutate_deployment(
            tenant_id=tenant_id,
            deployment_id=deployment_id,
            expected_revision=expected_revision,
            new_status="paused",
            new_rollout_percentage=dep.rollout_percentage,
            action="rollout_paused",
            actor_id=actor_id,
        )

    async def rollback_deployment(
        self,
        *,
        tenant_id: str,
        deployment_id: str,
        actor_id: str,
        expected_revision: int | None = None,
        supported_tools: set[str] | None = None,
    ) -> Deployment:
        dep = await self._dep_repo.get_deployment(
            tenant_id=tenant_id, deployment_id=deployment_id
        )
        prev_manifest = (
            await self._rel_repo.get_release(
                tenant_id=tenant_id, release_id=dep.previous_release_id
            )
            if dep.previous_release_id
            else None
        )
        validated_prev = validate_rollback_target(
            deployment_id=deployment_id,
            previous_manifest=prev_manifest,
            supported_tools=supported_tools,
        )
        return await self._dep_repo.mutate_deployment(
            tenant_id=tenant_id,
            deployment_id=deployment_id,
            expected_revision=expected_revision,
            new_status="rolled_back",
            new_rollout_percentage=0,
            new_release_id=validated_prev.release_id,
            new_previous_release_id=dep.release_id,
            action="rolled_back",
            actor_id=actor_id,
        )

    async def evaluate_and_record_health(
        self,
        *,
        tenant_id: str,
        deployment_id: str,
        error_rate: float,
        citation_accuracy: float,
        p95_latency_ms: float,
        sample_size: int,
        actor_id: str,
        incident_id: str | None = None,
        auto_pause_on_regression: bool = True,
    ) -> tuple[DeploymentHealthSnapshot, Deployment]:
        dep = await self._dep_repo.get_deployment(
            tenant_id=tenant_id, deployment_id=deployment_id
        )
        healthy, _ = evaluate_release_health(
            error_rate=error_rate,
            citation_accuracy=citation_accuracy,
            p95_latency_ms=p95_latency_ms,
            sample_size=sample_size,
        )
        snap = await self._dep_repo.record_health_check(
            tenant_id=tenant_id,
            deployment_id=deployment_id,
            release_id=dep.release_id,
            error_rate=error_rate,
            citation_accuracy=citation_accuracy,
            p95_latency_ms=p95_latency_ms,
            sample_size=sample_size,
            healthy=healthy,
            incident_id=incident_id,
        )
        if not healthy and auto_pause_on_regression and dep.status in {"deploying", "active"}:
            dep = await self.pause_deployment(
                tenant_id=tenant_id,
                deployment_id=deployment_id,
                actor_id=actor_id,
            )
        return snap, dep

    async def get_health_and_history(
        self, *, tenant_id: str, deployment_id: str
    ) -> dict[str, Any]:
        dep = await self._dep_repo.get_deployment(
            tenant_id=tenant_id, deployment_id=deployment_id
        )
        health = await self._dep_repo.list_health_checks(
            tenant_id=tenant_id, deployment_id=deployment_id
        )
        revisions: list[DeploymentRevision] = await self._dep_repo.list_revisions(
            tenant_id=tenant_id, deployment_id=deployment_id
        )
        return {"deployment": dep, "health_checks": health, "revisions": revisions}

    async def resolve_execution_pinning(
        self,
        *,
        tenant_id: str,
        deployment_id: str,
        execution_key: str,
    ) -> ExecutionPinningMetadata:
        dep = await self._dep_repo.get_deployment(
            tenant_id=tenant_id, deployment_id=deployment_id
        )
        chosen_release_id = route_execution_release(
            deployment=dep, execution_key=execution_key
        )
        manifest = await self._rel_repo.get_release(
            tenant_id=tenant_id, release_id=chosen_release_id
        )
        return pin_execution_metadata(deployment=dep, resolved_manifest=manifest)
