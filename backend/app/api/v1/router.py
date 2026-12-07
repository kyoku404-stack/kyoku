"""KEEP Enterprise Platform — API v1 Master Router.

Mounts and registers all v1 modular sub-routers.
"""

from backend.app.api.v1.activity import router as activity_router
from backend.app.api.v1.agent_collaboration import router as agent_collaboration_router
from backend.app.api.v1.agent_executions import router as agent_executions_router
from backend.app.api.v1.agent_security import router as agent_security_router
from backend.app.api.v1.agent_workflows import router as agent_workflows_router
from backend.app.api.v1.agents import router as agents_router
from backend.app.api.v1.ai import router as ai_router
from backend.app.api.v1.analytics import router as analytics_router
from backend.app.api.v1.approvals import router as approvals_router
from backend.app.api.v1.assistant import router as assistant_router
from backend.app.api.v1.audit import router as audit_router
from backend.app.api.v1.auth import router as auth_router
from backend.app.api.v1.autonomous_workflows import (
    router as autonomous_workflows_router,
)
from backend.app.api.v1.chat import router as chat_router
from backend.app.api.v1.collaboration import router as collaboration_router
from backend.app.api.v1.connectors import router as connectors_router
from backend.app.api.v1.dashboard import router as dashboard_router
from backend.app.api.v1.departments import router as departments_router
from backend.app.api.v1.documents import router as documents_router
from backend.app.api.v1.evaluation import router as evaluation_router
from backend.app.api.v1.events import router as events_router
from backend.app.api.v1.governance import router as governance_router
from backend.app.api.v1.graph import router as graph_router
from backend.app.api.v1.health import router as health_router
from backend.app.api.v1.incidents import router as incidents_router
from backend.app.api.v1.ingestion import router as ingestion_router
from backend.app.api.v1.intelligence import router as intelligence_router
from backend.app.api.v1.invitations import router as invitations_router
from backend.app.api.v1.members import router as members_router
from backend.app.api.v1.memory import router as memory_router
from backend.app.api.v1.metrics import router as metrics_router
from backend.app.api.v1.notifications import router as notifications_router
from backend.app.api.v1.observability import router as observability_router
from backend.app.api.v1.organizations import router as organizations_router
from backend.app.api.v1.planning import router as planning_router
from backend.app.api.v1.plugins import router as plugins_router
from backend.app.api.v1.projects import router as projects_router
from backend.app.api.v1.rag import router as rag_router
from backend.app.api.v1.release import router as release_router
from backend.app.api.v1.releases import router as releases_router
from backend.app.api.v1.research import router as research_router
from backend.app.api.v1.search import router as search_router
from backend.app.api.v1.security import router as security_router
from backend.app.api.v1.system import router as system_router
from backend.app.api.v1.teams import router as teams_router
from backend.app.api.v1.tools import router as tools_router
from backend.app.api.v1.triggers import router as triggers_router
from backend.app.api.v1.users import router as users_router
from backend.app.api.v1.workflows import router as workflows_router
from fastapi import APIRouter

api_v1_router = APIRouter()

api_v1_router.include_router(auth_router)
api_v1_router.include_router(audit_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(organizations_router)
api_v1_router.include_router(departments_router)
api_v1_router.include_router(teams_router)
api_v1_router.include_router(projects_router)
api_v1_router.include_router(invitations_router)
api_v1_router.include_router(members_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(graph_router)
api_v1_router.include_router(ingestion_router)
api_v1_router.include_router(rag_router)
api_v1_router.include_router(assistant_router)
api_v1_router.include_router(dashboard_router)
api_v1_router.include_router(activity_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(search_router)
api_v1_router.include_router(chat_router)
api_v1_router.include_router(ai_router)
api_v1_router.include_router(agents_router)
api_v1_router.include_router(agent_executions_router)
api_v1_router.include_router(agent_workflows_router)
api_v1_router.include_router(planning_router)
api_v1_router.include_router(research_router)
api_v1_router.include_router(tools_router)
api_v1_router.include_router(memory_router)
api_v1_router.include_router(analytics_router)
api_v1_router.include_router(connectors_router)
api_v1_router.include_router(collaboration_router)
api_v1_router.include_router(agent_collaboration_router)
api_v1_router.include_router(autonomous_workflows_router)
api_v1_router.include_router(triggers_router)
api_v1_router.include_router(intelligence_router)
api_v1_router.include_router(approvals_router)
api_v1_router.include_router(evaluation_router)
api_v1_router.include_router(observability_router)
api_v1_router.include_router(agent_security_router)
api_v1_router.include_router(governance_router)
api_v1_router.include_router(incidents_router)
api_v1_router.include_router(releases_router)
api_v1_router.include_router(events_router)
api_v1_router.include_router(security_router)
api_v1_router.include_router(workflows_router)
api_v1_router.include_router(plugins_router)
api_v1_router.include_router(system_router)
api_v1_router.include_router(release_router)
api_v1_router.include_router(health_router)
api_v1_router.include_router(metrics_router)
