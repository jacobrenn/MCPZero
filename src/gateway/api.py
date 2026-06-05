import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from src.gateway.server import MCPZeroTrustServer
from src.paths import IDENTITIES_PATH, POLICIES_PATH

logger = logging.getLogger("MCP-FastAPI")


class ToolRequest(BaseModel):
    action: str
    arguments: Dict[str, Any] = Field(default_factory=dict)


class ToolResponse(BaseModel):
    result: Optional[Any] = None
    error: Optional[str] = None
    code: int


def _resolve_path(value: str | Path | None, default: Path) -> str:
    return str(Path(value).expanduser().resolve()) if value else str(default)


def create_app(
    identities_path: str | Path | None = None,
    policies_path: str | Path | None = None,
) -> FastAPI:
    """Create the FastAPI app and wire it to the gateway core."""
    resolved_identities_path = _resolve_path(
        identities_path or os.getenv("MCP_IDENTITIES_PATH"),
        IDENTITIES_PATH,
    )
    resolved_policies_path = _resolve_path(
        policies_path or os.getenv("MCP_POLICIES_PATH"),
        POLICIES_PATH,
    )

    gateway_core = MCPZeroTrustServer(
        identities_path=resolved_identities_path,
        policies_path=resolved_policies_path,
    )

    app = FastAPI(
        title="MCP Zero Trust Gateway",
        description="A secure gateway for AI agents to access tools with granular permissions.",
        version="1.0.0",
    )

    async def verify_token(x_mcp_token: str = Header(...)) -> str:
        """Require the token header. Actual token validation happens in the gateway core."""
        if not x_mcp_token:
            raise HTTPException(status_code=401, detail="X-MCP-Token header missing")
        return x_mcp_token

    @app.post("/execute", response_model=ToolResponse)
    async def execute_tool(
        request: ToolRequest,
        token: str = Depends(verify_token),
    ) -> Dict[str, Any]:
        """Run a tool action through the zero-trust pipeline."""
        logger.info("Executing action %s for token %s...", request.action, token[:5])

        response = gateway_core.handle_request(
            token=token,
            tool_action=request.action,
            arguments=request.arguments,
        )

        code = response.get("code", 500)
        if code != 200:
            raise HTTPException(status_code=code, detail=response.get("error", "Unknown error"))

        return response

    @app.get("/tools")
    async def list_my_tools(token: str = Depends(verify_token)) -> Dict[str, Any]:
        """Return the tool actions allowed for the authenticated agent."""
        tools = gateway_core.list_available_tools(token)
        return {"allowed_tools": tools}

    @app.get("/health")
    async def health_check() -> Dict[str, str]:
        return {"status": "online", "gateway": "zero-trust-active"}

    return app


app = create_app()
