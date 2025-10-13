"""Console entry point for running the ActivityWatch MCP server."""

from __future__ import annotations

import asyncio
import os

import uvicorn

from .server import create_app


async def _serve() -> None:
    app = create_app()
    host = os.getenv("AW_MCP_HOST", "127.0.0.1")
    port = int(os.getenv("AW_MCP_PORT", "8001"))
    # Increase timeout for long-running operations (e.g., large time range queries)
    timeout_keep_alive = int(os.getenv("AW_MCP_KEEPALIVE_TIMEOUT", "300"))  # 5 minutes
    config = uvicorn.Config(
        app,
        host=host,
        port=port,
        log_level="info",
        timeout_keep_alive=timeout_keep_alive,
    )
    server = uvicorn.Server(config)
    await server.serve()


def main() -> None:
    """Run the MCP server using uvicorn."""

    asyncio.run(_serve())


if __name__ == "__main__":  # pragma: no cover - manual entry point
    main()
