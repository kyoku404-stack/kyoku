"""Phase 4.17 Containment & Recovery Engine package."""

from backend.app.agents.recovery.containment import execute_containment_handler
from backend.app.agents.recovery.contracts import (
    ActionCategory,
    ActionStatus,
    ResponseAction,
    ResponseActionAttempt,
    ResponseActionSpec,
)
from backend.app.agents.recovery.execution_recovery import (
    ensure_no_duplicate_side_effect,
    execute_recovery_handler,
)
from backend.app.agents.recovery.policies import authorize_response_action
from backend.app.agents.recovery.recovery_planner import recommend_recovery_actions
from backend.app.agents.recovery.response_registry import (
    ALLOWLISTED_RESPONSE_ACTIONS,
    ResponseRegistry,
)
from backend.app.agents.recovery.verification import evaluate_recovery_verification

__all__ = [
    "ALLOWLISTED_RESPONSE_ACTIONS",
    "ActionCategory",
    "ActionStatus",
    "ResponseAction",
    "ResponseActionAttempt",
    "ResponseActionSpec",
    "ResponseRegistry",
    "authorize_response_action",
    "ensure_no_duplicate_side_effect",
    "evaluate_recovery_verification",
    "execute_containment_handler",
    "execute_recovery_handler",
    "recommend_recovery_actions",
]
