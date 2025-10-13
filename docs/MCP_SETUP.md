# MCP Server Setup Guide

This guide explains how to configure and connect to the ActivityWatch Narrator MCP server.

## Overview

The ActivityWatch Narrator MCP server exposes ActivityWatch data through the Model Context Protocol (MCP), allowing AI assistants to access and analyze your activity data.

## Available Tools

The server provides 5 tools:

1. **get_activitywatch_status** - Check if ActivityWatch is available
2. **list_activitywatch_buckets** - List all available data buckets
3. **get_bucket_events** - Fetch raw events from a specific bucket
4. **get_enriched_activities** - Get processed activity data for a time range
5. **generate_activity_summary** - Create narrative summaries of activities

## Configuration

### For Claude Desktop

Add the following to your Claude Desktop configuration file:

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`  
**Linux**: `~/.config/Claude/claude_desktop_config.json`  
**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

#### Option 1: Using uvx (Recommended - No Installation Required)

```json
{
  "mcpServers": {
    "activitywatch-narrator": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/activitywatch/aw-narrator",
        "aw-narrator-mcp"
      ],
      "env": {
        "AW_MCP_ACTIVITYWATCH_URL": "http://localhost:5600"
      }
    }
  }
}
```

#### Option 2: Using uvx from local directory

```json
{
  "mcpServers": {
    "activitywatch-narrator": {
      "command": "uvx",
      "args": [
        "--from",
        "/home/owner/CascadeProjects/activitywatch-narrator",
        "aw-narrator-mcp"
      ],
      "env": {
        "AW_MCP_ACTIVITYWATCH_URL": "http://localhost:5600"
      }
    }
  }
}
```

**Important**: Update the path to match your installation directory.

#### Option 3: Using Python module directly

```json
{
  "mcpServers": {
    "activitywatch-narrator": {
      "command": "python",
      "args": ["-m", "aw_narrator.mcp"],
      "cwd": "/home/owner/CascadeProjects/activitywatch-narrator",
      "env": {
        "AW_MCP_HOST": "127.0.0.1",
        "AW_MCP_PORT": "8001",
        "AW_MCP_ACTIVITYWATCH_URL": "http://localhost:5600"
      }
    }
  }
}
```

**Important**: Update the `cwd` path to match your installation directory.

### For Other MCP Clients (LMStudio, etc.)

The server provides multiple MCP transport options:

1. **Start the server manually**:
   ```bash
   python -m aw_narrator.mcp
   ```

2. **Connect via MCP Transports**:
   - **SSE (Server-Sent Events)**: `http://127.0.0.1:8001/sse` ← **Recommended for LMStudio**
   - **HTTP Messages**: `http://127.0.0.1:8001/messages`
   - **StreamableHTTP**: `http://127.0.0.1:8001/mcp`
   - **Health Check**: `http://127.0.0.1:8001/health`

The SSE endpoint uses `content-type: text/event-stream` and is the standard MCP transport for browser-based and streaming clients like LMStudio.

### Environment Variables

Configure the server behavior with these environment variables:

- **AW_MCP_HOST** - Server host (default: `127.0.0.1`)
- **AW_MCP_PORT** - Server port (default: `8001`)
- **AW_MCP_ACTIVITYWATCH_URL** - ActivityWatch instance URL (default: `http://localhost:5600`)
- **AW_MCP_KEEPALIVE_TIMEOUT** - Server keepalive timeout in seconds (default: `300`)
- **AW_CLIENT_TIMEOUT** - ActivityWatch client request timeout in seconds (default: `60`)

#### Timeout Configuration

If you experience timeouts with LMStudio or other MCP clients, especially when querying large time ranges, increase the timeout values:

```bash
# Increase timeouts for large queries
export AW_MCP_KEEPALIVE_TIMEOUT=600  # 10 minutes
export AW_CLIENT_TIMEOUT=120         # 2 minutes
python -m aw_narrator.mcp
```

Or in Claude Desktop config:
```json
{
  "mcpServers": {
    "activitywatch-narrator": {
      "command": "python",
      "args": ["-m", "aw_narrator.mcp"],
      "cwd": "/path/to/activitywatch-narrator",
      "env": {
        "AW_MCP_ACTIVITYWATCH_URL": "http://localhost:5600",
        "AW_MCP_KEEPALIVE_TIMEOUT": "600",
        "AW_CLIENT_TIMEOUT": "120"
      }
    }
  }
}
```

## Prerequisites

1. **ActivityWatch must be running** on `http://localhost:5600` (or your configured URL)
2. **Python 3.11+** installed
3. **Project dependencies** installed:
   ```bash
   pip install -e .
   ```

## Testing the Connection

### 1. Start the server
```bash
python -m aw_narrator.mcp
```

### 2. Check server health
```bash
curl http://127.0.0.1:8001/health
```

Expected response:
```json
{
  "status": "ok",
  "default_activitywatch_url": "http://localhost:5600",
  "tools": [
    "get_activitywatch_status",
    "list_activitywatch_buckets",
    "get_bucket_events",
    "get_enriched_activities",
    "generate_activity_summary"
  ]
}
```

### 3. Test ActivityWatch connection
```bash
curl -X POST http://127.0.0.1:8001/mcp/messages \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "get_activitywatch_status"
    }
  }'
```

## Usage Examples

Once connected through Claude Desktop or another MCP client, you can ask questions like:

- "What ActivityWatch buckets are available?"
- "Show me my activities from 9am to 5pm today"
- "Generate a summary of what I worked on yesterday"
- "What apps did I use this morning?"

## Troubleshooting

### LMStudio Timeout Issues

**Symptom**: Requests timeout when using the MCP server from LMStudio

**Causes**:
- Large time ranges take longer to process
- ActivityWatch has many events to fetch
- Default timeout (10s) is too short

**Solutions**:

1. **Increase timeouts** (recommended):
   ```bash
   export AW_MCP_KEEPALIVE_TIMEOUT=600
   export AW_CLIENT_TIMEOUT=120
   python -m aw_narrator.mcp
   ```

2. **Query smaller time ranges**:
   - Use shorter date ranges (e.g., single day instead of week)
   - Use the `limit` parameter for bucket queries

3. **Check server logs** for specific errors:
   - Server runs with `log_level="info"` by default
   - Look for timeout errors or ActivityWatch connection issues

4. **Verify ActivityWatch is responsive**:
   ```bash
   curl http://localhost:5600/api/0/info
   ```

### Server won't start

**Error**: Port already in use
- Check if another instance is running: `lsof -i :8001`
- Change the port: `AW_MCP_PORT=8002 python -m aw_narrator.mcp`

### ActivityWatch connection fails

**Error**: Cannot connect to ActivityWatch
- Verify ActivityWatch is running
- Check the URL is correct: `curl http://localhost:5600/api/0/info`
- Update `AW_MCP_ACTIVITYWATCH_URL` if using a different port
- Increase client timeout: `export AW_CLIENT_TIMEOUT=120`

### Claude Desktop doesn't see the server

1. Ensure the `cwd` path in config is correct
2. Restart Claude Desktop after config changes
3. Check Claude Desktop logs for errors
4. Verify Python and dependencies are accessible from the config path

## Development

To run the server in development mode:

```bash
# With custom settings
AW_MCP_HOST=0.0.0.0 AW_MCP_PORT=8002 python -m aw_narrator.mcp

# With uvicorn auto-reload
uvicorn aw_narrator.mcp.server:create_app --factory --reload --port 8001
```

## Security Notes

- The server binds to `127.0.0.1` by default (localhost only)
- Do not expose this server to the internet without authentication
- ActivityWatch data may contain sensitive personal information
- Use environment variables for configuration, never hardcode credentials

## See Also

- [MCP Documentation](https://modelcontextprotocol.io/)
- [ActivityWatch API Documentation](https://docs.activitywatch.net/)
- [FastMCP Documentation](https://github.com/jlowin/fastmcp)
