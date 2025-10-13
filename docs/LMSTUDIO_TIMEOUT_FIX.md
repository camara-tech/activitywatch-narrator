# LMStudio MCP Integration Fix

## Problems Fixed
1. **Timeout Issues**: The MCP server was timing out when used with LMStudio
2. **Missing SSE Transport**: LMStudio requires SSE (Server-Sent Events) with `content-type: text/event-stream`

## Root Causes
1. **ActivityWatch client timeout**: Hardcoded at 10 seconds (too short for large queries)
2. **Server keepalive timeout**: Default uvicorn timeout wasn't configured for long-running operations
3. **Missing SSE endpoint**: Only streamable HTTP was mounted, LMStudio needs SSE
4. **No CORS support**: Browser-based MCP clients might have issues

## Changes Made

### 1. Increased ActivityWatch Client Timeout
**File**: `src/aw_narrator/adapters/activitywatch.py`

- Changed default timeout from **10 seconds → 60 seconds**
- Added `timeout` parameter to `ActivityWatchClient.__init__()`
- Added `AW_CLIENT_TIMEOUT` environment variable support

```python
# Before
self.timeout = 10.0

# After
default_timeout = float(os.getenv("AW_CLIENT_TIMEOUT", "60.0"))
self.timeout = timeout if timeout is not None else default_timeout
```

### 2. Added Server Keepalive Timeout
**File**: `src/aw_narrator/mcp/__main__.py`

- Added `timeout_keep_alive` parameter to uvicorn config
- Default: **5 minutes (300 seconds)**
- Configurable via `AW_MCP_KEEPALIVE_TIMEOUT` environment variable

```python
timeout_keep_alive = int(os.getenv("AW_MCP_KEEPALIVE_TIMEOUT", "300"))
config = uvicorn.Config(
    app,
    host=host,
    port=port,
    log_level="info",
    timeout_keep_alive=timeout_keep_alive,
)
```

### 3. Added SSE Transport
**File**: `src/aw_narrator/mcp/server.py`

- Mounted FastMCP's `sse_app()` to provide `/sse` endpoint
- Provides proper `content-type: text/event-stream` header
- This is what LMStudio expects for MCP connections

```python
# Mount SSE transport for LMStudio and other SSE-based clients
app.mount("", mcp_server.sse_app())
```

### 4. Added CORS Middleware
**File**: `src/aw_narrator/mcp/server.py`

- Added `CORSMiddleware` to FastAPI app
- Allows all origins (safe for local MCP servers)
- Fixes browser-based MCP client issues

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Usage

### Quick Fix (Environment Variables)
```bash
# Increase timeouts before starting
export AW_MCP_KEEPALIVE_TIMEOUT=600  # 10 minutes
export AW_CLIENT_TIMEOUT=120         # 2 minutes
python -m aw_narrator.mcp
```

### For LMStudio Configuration
If using with LMStudio's MCP support, add timeouts to your config:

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

### For Claude Desktop
Same approach - add to `claude_desktop_config.json`:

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

### Connect from LMStudio
Use the SSE endpoint:
```
http://127.0.0.1:8001/sse
```

The server will respond with `content-type: text/event-stream` and provide the MCP protocol over Server-Sent Events.

## Available Endpoints

| Endpoint | Transport | Purpose |
|----------|-----------|---------|  
| `/sse` | SSE | **Server-Sent Events for LMStudio** ← Use this |
| `/messages` | HTTP | Request/response messages |
| `/mcp` | StreamableHTTP | Alternative HTTP streaming |
| `/health` | HTTP | Health check and server info |

## Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `AW_CLIENT_TIMEOUT` | 60s | ActivityWatch HTTP requests |
| `AW_MCP_KEEPALIVE_TIMEOUT` | 300s | Server connection keepalive |
| `AW_MCP_HOST` | 127.0.0.1 | Server bind address |
| `AW_MCP_PORT` | 8001 | Server port |
| `AW_MCP_ACTIVITYWATCH_URL` | http://localhost:5600 | ActivityWatch server URL |

## Testing the Fix

### 1. Start server with increased timeouts
```bash
AW_MCP_KEEPALIVE_TIMEOUT=600 AW_CLIENT_TIMEOUT=120 python -m aw_narrator.mcp
```

### 2. Verify server is running
```bash
curl http://127.0.0.1:8001/health
```

### 3. Test with a large time range query
Use LMStudio or another MCP client to query a week of data:
- Tool: `get_enriched_activities`
- Parameters: 
  - `start`: 7 days ago
  - `end`: today

The request should now complete without timing out.

## Performance Considerations

**Large queries may still be slow**. Consider:

1. **Use smaller time ranges**: Query day-by-day instead of week-by-week
2. **Use limit parameter**: For bucket events, limit results
3. **Optimize ActivityWatch**: Ensure your ActivityWatch instance is responsive
4. **Check database size**: Very large ActivityWatch databases may need optimization

## Backwards Compatibility

These changes are **fully backwards compatible**:
- Default timeout increased from 10s → 60s (better default)
- Old behavior can be restored: `export AW_CLIENT_TIMEOUT=10`
- No breaking API changes

## Related Files Updated

- ✅ `src/aw_narrator/adapters/activitywatch.py` - Client timeout (10s → 60s)
- ✅ `src/aw_narrator/mcp/__main__.py` - Server keepalive timeout (300s default)
- ✅ `src/aw_narrator/mcp/server.py` - Added SSE transport + CORS middleware
- ✅ `docs/MCP_SETUP.md` - Documentation with SSE endpoint info
- ✅ `docs/LMSTUDIO_TIMEOUT_FIX.md` - This guide
- ✅ `mcp-config.json` - Example config with timeouts

## See Also

- [MCP Setup Guide](MCP_SETUP.md) - Full configuration documentation
- [uvicorn timeout settings](https://www.uvicorn.org/settings/#timeouts)
- [ActivityWatch API](https://docs.activitywatch.net/en/latest/api.html)
