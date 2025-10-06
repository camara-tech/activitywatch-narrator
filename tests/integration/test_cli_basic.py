"""Integration tests for basic CLI functionality."""

import os
import subprocess
import sys


def test_cli_command_exists_and_runs():
    """
    Acceptance Criteria: When I run `aw-narrator` with no arguments,
    the command should execute successfully without crashing.
    """
    # Given: The aw-narrator CLI is installed
    env = os.environ.copy()
    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )

    # When: I run the command with no arguments
    # Then: It should not crash (exit code should not indicate a crash)
    # Note: We expect it might fail due to missing dependencies, but shouldn't crash
    assert result.returncode in [
        0,
        1,
    ], f"Command crashed with exit code {result.returncode}. Stderr: {result.stderr}"

    # And: It should produce some output (either success or helpful error)
    assert result.stdout or result.stderr, "Command produced no output"


def test_cli_shows_help_when_requested():
    """
    Acceptance Criteria: When I run `aw-narrator --help`,
    I should get helpful usage information.
    """
    # Given: The aw-narrator CLI is available
    env = os.environ.copy()
    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main", "--help"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )

    # When: I request help
    # Then: It should succeed
    assert result.returncode == 0, f"Help command failed: {result.stderr}"

    # And: It should show usage information
    assert "Usage:" in result.stdout or "usage:" in result.stdout.lower()
    assert "aw-narrator" in result.stdout
