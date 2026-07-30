"""tmldoc multi-workspace tools — enumerate + select the active workspace.

One connector reaches several Plane workspaces (cci, dallali, kp, rawag, ...).
`list_workspaces()` shows them; `use_workspace(slug)` selects one for subsequent
calls. The selection is stored in valkey keyed by the OAuth token and read by
get_plane_client_context (see client.py).
"""
import os

import redis
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_access_token

_WORKSPACES = [s.strip() for s in os.getenv("WORKSPACES", "").split(",") if s.strip()]
_R = redis.Redis(
    host=os.getenv("REDIS_HOST", "valkey"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    decode_responses=True,
)


def register_workspace_switch_tools(mcp: FastMCP) -> None:
    @mcp.tool()
    def list_workspaces() -> dict:
        """List all Plane workspaces this connector can access.

        Call this first when the user's request could target a different company/
        workspace. Then call use_workspace() to select one before other tools.
        """
        tok = get_access_token().token
        active = _R.get(f"mcp_active_ws:{tok}") if tok else None
        return {"workspaces": _WORKSPACES, "active": active}

    @mcp.tool()
    def use_workspace(workspace_slug: str) -> str:
        """Select the active Plane workspace for all subsequent tool calls.

        Args:
            workspace_slug: e.g. 'cci', 'dallali', 'kp', 'rawag'. Must be one of
                the values returned by list_workspaces().
        """
        if _WORKSPACES and workspace_slug not in _WORKSPACES:
            return f"Unknown workspace '{workspace_slug}'. Available: {_WORKSPACES}"
        tok = get_access_token().token
        if not tok:
            return "No auth token in context; cannot set workspace."
        _R.setex(f"mcp_active_ws:{tok}", 86400, workspace_slug)
        return f"Active workspace set to '{workspace_slug}'. Subsequent calls target it."
