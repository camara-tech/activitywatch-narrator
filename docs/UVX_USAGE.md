# uvx Usage Guide

This document explains how to run ActivityWatch Narrator using `uvx` across different environments.

## What Changed

### 1. Added MCP Server Entry Point

In `pyproject.toml`:
```toml
[project.scripts]
aw-narrator = "aw_narrator.cli.main:main"
aw-narrator-mcp = "aw_narrator.mcp.__main__:main"  # NEW
```

This allows running the MCP server with a dedicated command instead of `python -m aw_narrator.mcp`.

### 2. Updated Documentation

- README.md now includes uvx installation and usage instructions
- MCP_SETUP.md includes uvx-based configuration for Claude Desktop
- mcp-config.json shows both uvx and Python module approaches

## Usage by Environment

### On Standard Linux/macOS/Windows

uvx works out of the box:

```bash
# Run from PyPI (once published)
uvx aw-narrator

# Run from Git repository
uvx --from git+https://github.com/activitywatch/aw-narrator aw-narrator

# Run from local directory
cd /path/to/activitywatch-narrator
uvx --from . aw-narrator

# Run MCP server
uvx --from . aw-narrator-mcp
```

### On NixOS

**Issue**: uvx has compatibility issues with NixOS due to dynamic linking constraints.

**Solution**: Use the Nix-based workflow instead:

#### Option 1: Use the Nix package (Recommended)
```bash
# Build and run using Nix
nix run .#aw-narrator

# Enter development shell
nix develop

# Then run normally
python -m aw_narrator.cli.main
python -m aw_narrator.mcp
```

#### Option 2: Use the existing bash wrapper
```bash
# The wrapper handles PYTHONPATH correctly
./aw-narrator --help
./aw-narrator --yesterday
```

#### Option 3: Run the module directly
```bash
# In Nix dev shell
export PYTHONPATH=src:$PYTHONPATH
python -m aw_narrator.cli.main
python -m aw_narrator.mcp
```

## Claude Desktop Configuration

### For Non-NixOS Systems (using uvx)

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

### For NixOS Systems

```json
{
  "mcpServers": {
    "activitywatch-narrator": {
      "command": "nix",
      "args": [
        "run",
        "/path/to/activitywatch-narrator#aw-narrator-mcp"
      ],
      "env": {
        "AW_MCP_ACTIVITYWATCH_URL": "http://localhost:5600"
      }
    }
  }
}
```

Or using Python module:

```json
{
  "mcpServers": {
    "activitywatch-narrator": {
      "command": "python",
      "args": ["-m", "aw_narrator.mcp"],
      "cwd": "/path/to/activitywatch-narrator",
      "env": {
        "AW_MCP_ACTIVITYWATCH_URL": "http://localhost:5600"
      }
    }
  }
}
```

## Benefits of uvx

1. **No installation required** - Runs in isolated environments
2. **Always latest version** - Can pull directly from Git
3. **Clean dependencies** - No conflicts with system packages
4. **Easy updates** - Just re-run the command
5. **Cross-platform** - Works on Linux, macOS, and Windows

## Limitations

### NixOS Compatibility

uvx has known issues on NixOS due to:
- Dynamic linking constraints in Nix store
- Isolated filesystem model
- Python package management differences

**Workaround**: Use Nix's native package management instead.

### First Run Performance

The first uvx run will:
1. Download/install dependencies
2. Build the package
3. Cache the environment

Subsequent runs are much faster.

## Testing uvx Integration

### Test CLI
```bash
# Help text
uvx --from . aw-narrator --help

# Version
uvx --from . aw-narrator --version

# Run with arguments
uvx --from . aw-narrator --yesterday
```

### Test MCP Server
```bash
# Start server
uvx --from . aw-narrator-mcp

# In another terminal, test health endpoint
curl http://127.0.0.1:8001/health
```

## Publishing to PyPI

Once published to PyPI, users can run without specifying the source:

```bash
# Simple invocation
uvx aw-narrator

# MCP server
uvx aw-narrator-mcp

# Specific version
uvx aw-narrator@0.1.0
```

## Comparison with Other Methods

| Method | Pros | Cons | Best For |
|--------|------|------|----------|
| **uvx** | No installation, isolated, easy | NixOS issues, slower first run | Quick testing, CI/CD |
| **pip install** | Fast, traditional, well-known | Pollutes environment, conflicts | Development, stable installs |
| **Nix package** | Reproducible, isolated, NixOS-native | Nix-specific, learning curve | NixOS users, reproducibility |
| **Bash wrapper** | Simple, direct, no deps | Dev-only, not portable | Development workflow |

## Troubleshooting

### Error: "Failed to build"
- **NixOS**: Use Nix instead of uvx
- **Others**: Check Python version (requires 3.11+)

### Error: "Command not found: uvx"
```bash
# Install uv (includes uvx)
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Error: "Module not found"
- Ensure you're in the correct directory
- Check `pyproject.toml` exists
- Verify `src/aw_narrator/__init__.py` exists

## Further Reading

- [uv documentation](https://docs.astral.sh/uv/)
- [MCP documentation](https://modelcontextprotocol.io/)
- [NixOS Python guide](https://nixos.wiki/wiki/Python)
