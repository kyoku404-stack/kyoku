"""Database Migrations Integration Test Suite.

Validates Alembic configuration, migration scripts, revision history,
and schema metadata consistency.
"""

from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

from backend.app.db.base import Base
from backend.migrations.versions.daede4011b68_initial_schema import downgrade, revision, upgrade


class TestDatabaseMigrations:
    """Validates Alembic migrations and schema metadata integrity."""

    def test_alembic_configuration_and_scripts(self):
        """Validates that alembic.ini points to valid migration directory and revisions."""
        root_dir = Path(__file__).resolve().parents[2]
        alembic_ini = root_dir / "backend" / "alembic.ini"
        assert alembic_ini.exists(), "backend/alembic.ini must exist"

        config = Config(str(alembic_ini))
        config.set_main_option(
            "script_location", str(root_dir / "backend" / "migrations").replace("\\", "/")
        )
        config.set_main_option("version_locations", "")
        script = ScriptDirectory.from_config(config)

        # Get all revisions
        revisions = list(script.walk_revisions())
        assert len(revisions) >= 1, "At least one migration revision must be present"

        head_revision = script.get_current_head()
        assert head_revision in (
            "c3d4e5f6a7b8",
            "d4e5f6a7b8c9",
            "e5f6a7b8c9d0",
            "f6a7b8c9d0e1",
            "a8b9c0d1e2f3",
            "b9c0d1e2f3a4",
            "c0d1e2f3a4b5",
            "d2e3f4a5b6c7",
            "e3f4a5b6c7d8",
            "f4a5b6c7d8e9",
            "0a1b2c3d4e5f",
            "1b2c3d4e5f6a",
            "2c3d4e5f6a7b",
            "3d4e5f6a7b8c",
            "4e5f6a7b8c9d",
            "5f6a7b8c9d0e",
            "6a7b8c9d0e1f",
            "7b8c9d0e1f2a",
            "8c9d0e1f2a3b",
            "9d0e1f2a3b4c",
            "0e1f2a3b4c5d",
            "1f2a3b4c5d6e",
            "2a3b4c5d6e7f",
            "3b4c5d6e7f8a",
            "4c5d6e7f8a9b",
            "5d6e7f8a9b0c",
            "6e7f8a9b0c1d",
            "7f8a9b0c1d2e",
            "8a9b0c1d2e3f",
        )

    def test_schema_metadata_tables_completeness(self):
        """Validates that Base.metadata contains all core entity and association tables."""
        table_names = set(Base.metadata.tables.keys())
        expected_tables = {
            "organizations",
            "teams",
            "users",
            "projects",
            "project_users",
            "documents",
            "document_chunks",
            "meetings",
            "tasks",
            "chat_sessions",
            "chat_messages",
            "activity_logs",
            "kg_entities",
            "kg_relationships",
            "ingestion_jobs",
            "rag_queries",
            "rag_feedbacks",
            "assistant_workflows",
            "assistant_tasks",
            "assistant_approvals",
            "assistant_reports",
            "analytics_snapshots",
            "ai_recommendations",
            "detected_anomalies",
            "connectors",
            "connector_sync_jobs",
            "connector_sync_logs",
            "workspaces",
            "workspace_members",
            "document_comments",
            "document_version_history",
            "collaboration_activities",
            "security_mfa_credentials",
            "security_audit_logs",
            "security_data_classifications",
            "security_ai_governance_logs",
            "security_compliance_policies",
            "security_data_retention_rules",
            "security_erasure_requests",
            "security_threat_alerts",
            "workflows",
            "workflow_steps",
            "workflow_executions",
            "workflow_execution_steps",
            "workflow_approvals",
            "notifications",
            "notification_preferences",
            "workflow_templates",
            "plugins",
            "plugin_manifests",
            "plugin_installations",
            "plugin_permissions",
            "plugin_event_hooks",
            "plugin_execution_logs",
            "system_deployments",
            "system_backups",
            "system_health_snapshots",
            "system_audit_logs",
            "production_releases",
            "release_checklists",
            "security_audit_records",
            "agent_executions",
            "agent_checkpoints",
            "agent_workflow_executions",
            "agent_workflow_steps",
            "agent_plans",
            "agent_plan_revisions",
            "agent_plan_tasks",
            "agent_plan_events",
            "research_runs",
            "research_evidence",
            "research_findings",
            "research_events",
            "tool_invocations",
            "tool_audit_logs",
            "memories",
            "memory_proposals",
            "memory_versions",
            "memory_access_events",
            "collaboration_sessions",
            "collaboration_tasks",
            "collaboration_messages",
            "collaboration_findings",
            "collaboration_reviews",
            "collaboration_conflicts",
            "autonomous_workflows",
            "autonomous_workflow_steps",
            "autonomy_decisions",
            "autonomy_events",
            "autonomy_budgets",
            "events",
            "trigger_rules",
            "event_deliveries",
            "trigger_dispatches",
            "trigger_schedules",
            "event_audit_log",
            "intelligence_runs",
            "intelligence_insights",
            "intelligence_evidence",
            "intelligence_feedback",
            "intelligence_suppressions",
            "intelligence_audit_events",
            "approval_requests",
            "approval_decisions",
            "approval_audit_events",
            "approval_notifications",
            "approval_execution_links",
            "evaluation_datasets",
            "evaluation_cases",
            "evaluation_runs",
            "evaluation_case_results",
            "evaluation_traces",
            "evaluation_baselines",
            "evaluation_reports",
            "execution_diagnostics",
            "security_principals",
            "security_roles",
            "security_role_permissions",
            "security_principal_assignments",
            "security_policies",
            "security_audit_events",
            "security_alerts",
            "governance_targets",
            "governance_requirements",
            "governance_assessments",
            "governance_findings",
            "governance_decisions",
            "governance_evidence",
            "risk_register",
            "risk_mitigations",
            "governance_reviews",
            "governance_audit_events",
            "incidents",
            "incident_signals",
            "incident_events",
            "incident_resource_links",
            "incident_response_actions",
            "incident_action_attempts",
            "incident_verifications",
            "incident_postmortems",
            "agent_releases",
            "workflow_releases",
            "release_artifacts",
            "release_validation_runs",
            "release_validation_checks",
            "deployments",
            "deployment_revisions",
            "deployment_rollouts",
            "deployment_health_checks",
            "release_audit_events",
        }

        missing_tables = expected_tables - table_names
        assert not missing_tables, f"Missing tables in Base.metadata: {missing_tables}"

    def test_table_columns_and_mixins(self):
        """Validates that core tables have required UUIDs, timestamps, and soft delete mixins."""
        # 1. Check organizations table
        org_table = Base.metadata.tables["organizations"]
        assert "id" in org_table.c
        assert "name" in org_table.c
        assert "domain" in org_table.c
        assert "created_at" in org_table.c
        assert "updated_at" in org_table.c
        assert "is_deleted" in org_table.c

        # 2. Check users table
        user_table = Base.metadata.tables["users"]
        assert "id" in user_table.c
        assert "organization_id" in user_table.c
        assert "email" in user_table.c
        assert "hashed_password" in user_table.c
        assert "role" in user_table.c
        assert "created_at" in user_table.c
        assert "is_deleted" in user_table.c

        # 3. Check document_chunks table (pgvector embedding)
        chunk_table = Base.metadata.tables["document_chunks"]
        assert "id" in chunk_table.c
        assert "document_id" in chunk_table.c
        assert "chunk_index" in chunk_table.c
        assert "content" in chunk_table.c
        assert "embedding" in chunk_table.c
        assert "metadata_json" in chunk_table.c

    def test_initial_schema_migration_functions(self):
        """Validates that initial migration defines callable upgrade and downgrade functions."""
        assert revision == "daede4011b68"
        assert callable(upgrade)
        assert callable(downgrade)
