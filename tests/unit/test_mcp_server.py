"""Tests for the MCP FastAPI server."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from aw_narrator.mcp.server import create_app, mcp_server


@pytest.mark.asyncio
async def test_health_endpoint_lists_tools() -> None:
    app = create_app()

    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["tools"]


@pytest.mark.asyncio
async def test_mcp_server_has_registered_tools() -> None:
    tools = await mcp_server.list_tools()
    tool_names = {tool.name for tool in tools}

    expected = {
        "get_activitywatch_status",
        "list_activitywatch_buckets",
        "get_bucket_events",
        "get_enriched_activities",
        "generate_activity_summary",
    }

    assert expected.issubset(tool_names)
