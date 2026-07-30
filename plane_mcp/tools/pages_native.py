"""tmldoc: native Pages tools for self-hosted OSS Plane.

Pages live in Plane's app API (session-auth), which the public API / PAT can't
reach — so the upstream SDK page tools 404 on self-hosted. These tools call the
app API via the OAuth shim (which injects a session cookie), so any agent can
create/update/read documentation Pages through the one connector.

Pages = long-form docs (plans, roadmaps, meeting/CEO-call notes, specs).
Issues = trackable work.
"""
import os

import httpx
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_access_token

from plane_mcp.client import get_plane_client_context

_BASE = (os.getenv("PLANE_INTERNAL_BASE_URL") or os.getenv("PLANE_BASE_URL", "")).rstrip("/")


def _hdr():
    return {"Authorization": f"Bearer {get_access_token().token}", "Content-Type": "application/json"}


def _body(r):
    t = r.text or ""
    if t[:1] in ("{", "["):
        return r.json()
    return t[:400]


def register_native_page_tools(mcp: FastMCP) -> None:
    @mcp.tool()
    def create_page(project_id: str, name: str, description_html: str = "<p></p>") -> dict:
        """Create a documentation Page in a project (wiki-style).

        Use for long-form docs: plans, roadmaps, meeting/CEO-call notes, specs.
        (Issues are for trackable work.) Content is HTML in description_html.
        Targets the currently selected workspace (see use_workspace).
        """
        _, ws = get_plane_client_context()
        r = httpx.post(f"{_BASE}/api/workspaces/{ws}/projects/{project_id}/pages/",
                       json={"name": name, "description_html": description_html}, headers=_hdr(), timeout=30)
        return {"status": r.status_code, "page": _body(r)}

    @mcp.tool()
    def update_page(project_id: str, page_id: str,
                    description_html: str | None = None, name: str | None = None) -> dict:
        """Update a Page's content (description_html) and/or name."""
        _, ws = get_plane_client_context()
        payload: dict = {}
        if description_html is not None:
            payload["description_html"] = description_html
        if name is not None:
            payload["name"] = name
        r = httpx.patch(f"{_BASE}/api/workspaces/{ws}/projects/{project_id}/pages/{page_id}/",
                        json=payload, headers=_hdr(), timeout=30)
        return {"status": r.status_code, "page": _body(r)}

    @mcp.tool()
    def list_project_pages(project_id: str) -> dict:
        """List documentation Pages in a project (id + name)."""
        _, ws = get_plane_client_context()
        r = httpx.get(f"{_BASE}/api/workspaces/{ws}/projects/{project_id}/pages/", headers=_hdr(), timeout=30)
        return {"status": r.status_code, "pages": _body(r)}

    @mcp.tool()
    def get_page(project_id: str, page_id: str) -> dict:
        """Get a Page's full content (name + description_html)."""
        _, ws = get_plane_client_context()
        r = httpx.get(f"{_BASE}/api/workspaces/{ws}/projects/{project_id}/pages/{page_id}/", headers=_hdr(), timeout=30)
        return {"status": r.status_code, "page": _body(r)}
