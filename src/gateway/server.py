import logging
from typing import Any, Dict, List

from src.gateway.identity_manager import IdentityManager
from src.gateway.policy_engine import PolicyEngine
from src.tools import get_tool_by_action

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("MCP-Gateway")


class MCPZeroTrustServer:
    def __init__(self, identities_path: str, policies_path: str):
        self.identity_manager = IdentityManager(identities_path)
        self.policy_engine = PolicyEngine(policies_path)
        logger.info("MCP Zero Trust Gateway initialized.")

    def handle_request(self, token: str, tool_action: str, arguments: Dict[str, Any] | None = None) -> Dict[str, Any]:
        """Core request pipeline: token -> identity -> policy -> tool execution."""
        arguments = dict(arguments or {})
        logger.info("Request received for action: %s", tool_action)

        agent_id = self.identity_manager.get_identity_by_token(token)
        if not agent_id:
            logger.warning("Authentication failed for token: %s***", (token or "")[:5])
            return {"error": "Authentication failed: invalid token.", "code": 401}

        if not self.policy_engine.is_allowed(agent_id, tool_action):
            logger.warning("Authorization failed: agent %s attempted %s", agent_id, tool_action)
            return {
                "error": f"Forbidden: agent {agent_id} may not perform {tool_action}.",
                "code": 403,
            }

        tool_entry = get_tool_by_action(tool_action)
        if not tool_entry:
            logger.error("Policy allowed unregistered action: %s", tool_action)
            return {"error": "Internal server error: tool action is not registered.", "code": 500}

        _tool_instance, handler = tool_entry
        try:
            result = handler(agent_id, **arguments)
            logger.info("Successfully executed %s for agent %s", tool_action, agent_id)
            return {"result": result, "code": 200}
        except (PermissionError, ValueError, FileNotFoundError, NotADirectoryError) as exc:
            logger.warning("Rejected request for %s: %s", tool_action, exc)
            return {"error": str(exc), "code": 400}
        except Exception as exc:  # pragma: no cover - genuine unknown failure path
            logger.exception("Error executing tool %s", tool_action)
            return {"error": str(exc), "code": 500}

    def list_available_tools(self, token: str) -> List[str]:
        """Return only actions the authenticated agent is allowed to use."""
        agent_id = self.identity_manager.get_identity_by_token(token)
        if not agent_id:
            return []
        return sorted(self.policy_engine.resolve_permissions(agent_id))
