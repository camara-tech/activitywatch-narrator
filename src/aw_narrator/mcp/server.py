"""FastAPI-hosted MCP server exposing ActivityWatch data."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from dateutil import parser as date_parser
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from mcp.server.fastmcp import FastMCP

from aw_narrator.adapters.activitywatch import ActivityWatchClient
from aw_narrator.domain.models import Activity, TimeRange
from aw_narrator.streams.extractors import extract_enriched_activities_from_aw
from aw_narrator.streams.generators import create_activity_summary

DEFAULT_ACTIVITYWATCH_URL = os.getenv("AW_MCP_ACTIVITYWATCH_URL", "http://localhost:5600")


def _to_local_naive(dt: datetime) -> datetime:
    """Convert aware datetimes to local naive instances expected by ActivityWatch."""

    if dt.tzinfo is None:
        return dt
    return dt.astimezone().replace(tzinfo=None)


def _parse_time_range(start: str, end: str) -> TimeRange:
    """Parse ISO8601 time range strings into a domain `TimeRange`."""

    start_dt = _to_local_naive(date_parser.isoparse(start))
    end_dt = _to_local_naive(date_parser.isoparse(end))

    if end_dt <= start_dt:
        raise ValueError("End time must be after start time")

    return TimeRange(start=start_dt, end=end_dt)


def _serialize_activity(activity: Activity) -> dict[str, Any]:
    """Convert an `Activity` dataclass into a JSON-serialisable dict."""

    return {
        "timestamp": activity.timestamp.isoformat(),
        "app": activity.app,
        "title": activity.title,
        "duration_seconds": int(activity.duration.total_seconds()),
    }


async def _fetch_enriched_activities(
    base_url: str | None, time_range: TimeRange
) -> list[Activity]:
    """Helper to read enriched activities with a configurable base URL."""

    client = ActivityWatchClient(base_url or DEFAULT_ACTIVITYWATCH_URL)
    return await extract_enriched_activities_from_aw(client, time_range)


mcp_server = FastMCP(
    name="activitywatch-narrator",
    instructions=(
        "Use these tools to pull ActivityWatch buckets, events, and enriched activity "
        "streams. Combine the raw data and summaries to craft narrative reports."
    ),
)


@mcp_server.tool()
async def get_activitywatch_status(base_url: str | None = None) -> dict[str, Any]:
    """Return availability information for the ActivityWatch instance."""

    client = ActivityWatchClient(base_url or DEFAULT_ACTIVITYWATCH_URL)
    available = await client.is_server_available()
    return {"base_url": client.base_url, "available": available}


@mcp_server.tool()
async def list_activitywatch_buckets(base_url: str | None = None) -> dict[str, Any]:
    """List buckets exposed by ActivityWatch."""

    client = ActivityWatchClient(base_url or DEFAULT_ACTIVITYWATCH_URL)
    buckets = await client.get_buckets()
    return {"base_url": client.base_url, "count": len(buckets), "items": buckets}


@mcp_server.tool()
async def get_bucket_events(
    bucket_id: str,
    start: str,
    end: str,
    limit: int | None = None,
    base_url: str | None = None,
) -> dict[str, Any]:
    """Fetch raw events from a specific bucket within a time range."""

    time_range = _parse_time_range(start, end)
    client = ActivityWatchClient(base_url or DEFAULT_ACTIVITYWATCH_URL)
    events = await client.get_events(bucket_id, time_range, limit=limit)
    return {
        "base_url": client.base_url,
        "bucket_id": bucket_id,
        "time_range": {
            "start": time_range.start.isoformat(),
            "end": time_range.end.isoformat(),
        },
        "count": len(events),
        "items": events,
    }


@mcp_server.tool()
async def get_enriched_activities(
    start: str,
    end: str,
    base_url: str | None = None,
) -> dict[str, Any]:
    """Return enriched activities across ActivityWatch buckets for a time range."""

    time_range = _parse_time_range(start, end)
    activities = await _fetch_enriched_activities(base_url, time_range)
    serialised = [_serialize_activity(activity) for activity in activities]
    return {
        "time_range": {
            "start": time_range.start.isoformat(),
            "end": time_range.end.isoformat(),
        },
        "activity_count": len(serialised),
        "activities": serialised,
    }


@mcp_server.tool()
async def generate_activity_summary(
    start: str,
    end: str,
    base_url: str | None = None,
) -> dict[str, Any]:
    """Produce a structured narrative summary for a time range."""

    time_range = _parse_time_range(start, end)
    activities = await _fetch_enriched_activities(base_url, time_range)
    summary_text = create_activity_summary(activities)
    metadata = sorted({activity.app for activity in activities})
    return {
        "time_range": {
            "start": time_range.start.isoformat(),
            "end": time_range.end.isoformat(),
        },
        "activity_count": len(activities),
        "apps": metadata,
        "summary": summary_text,
    }


def create_app() -> FastAPI:
    """Create a FastAPI application with MCP SSE and HTTP transports.
    
    The server provides multiple MCP transport options:
    - SSE (Server-Sent Events) at /sse for LMStudio and similar clients
    - HTTP Messages at /messages for request/response style
    - StreamableHTTP at /mcp for streaming HTTP
    """

    app = FastAPI(
        title="ActivityWatch Narrator MCP Server",
    )

    # Add CORS middleware for browser-based MCP clients
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "*",  # Allow all origins for MCP servers (typically local)
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_class=JSONResponse)
    async def health() -> dict[str, Any]:  # pragma: no cover - trivial endpoint
        tools = await mcp_server.list_tools()
        return {
            "status": "ok",
            "default_activitywatch_url": DEFAULT_ACTIVITYWATCH_URL,
            "tools": [tool.name for tool in tools],
            "transports": ["sse", "http", "streamable-http"],
        }

    # Mount SSE transport for LMStudio and other SSE-based clients
    # This provides /sse and /messages endpoints
    app.mount("", mcp_server.sse_app())
    
    # Also mount streamable HTTP for compatibility
    # This provides /mcp endpoint
    app.mount("", mcp_server.streamable_http_app())
    
    return app


__all__ = ["create_app", "mcp_server"]
