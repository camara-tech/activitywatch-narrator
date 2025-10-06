"""Integration tests for CLI with LMStudio provider."""

import os
import subprocess
import sys


def test_cli_with_lmstudio_provider():
    """
    Acceptance Criteria: When I run `aw-narrator` with LMStudio provider,
    Then it should generate a narrative using the real LLM.
    """
    # Given: LMStudio is running and CLI supports LLM provider selection
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.main",
            "--llm-provider",
            "lmstudio",
            "--last-hours",
            "1",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,  # LLM generation takes time
        env=env,
    )

    # When: I run the command with LMStudio provider
    # Then: It should succeed
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: The output should indicate it's using LMStudio
    output = result.stdout.lower()
    assert "lmstudio" in output or "real llm" in output

    # And: Should contain substantial AI-generated content
    assert len(result.stdout) > 200, "Should generate substantial AI content"

    # And: Should be in markdown format with real content
    assert "#" in result.stdout or "**" in result.stdout or "|" in result.stdout

    # And: Should not be the mock response
    assert (
        "Daily Activity Summary" not in result.stdout
        or "Morning Development" not in result.stdout
    )


def test_cli_lmstudio_with_help():
    """
    Acceptance Criteria: When I run `aw-narrator --help`,
    Then it should show the LLM provider options.
    """
    # Given: The CLI with LLM provider support
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main", "--help"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )

    # When: I request help
    # Then: It should show LLM provider options
    assert result.returncode == 0
    output = result.stdout.lower()
    assert "--llm-provider" in output or "llm" in output or "lmstudio" in output


def test_cli_fallback_when_lmstudio_unavailable():
    """
    Acceptance Criteria: When LMStudio is not available,
    the CLI should fallback gracefully.
    """
    # Given: A CLI configured to use a non-existent LMStudio server
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.main",
            "--llm-provider",
            "lmstudio",
            "--lmstudio-url",
            "http://localhost:9999",
            "--last-minutes",
            "30",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,  # Should timeout or fail quickly
        env=env,
    )

    # When: LMStudio is not available
    # Then: It should still succeed (not crash)
    assert (
        result.returncode == 0
    ), f"Should handle unavailable LMStudio gracefully. Error: {result.stderr}"

    # And: Should provide appropriate feedback
    output = result.stdout.lower()
    assert (
        "connection failed" in output
        or "fallback" in output
        or "unavailable" in output
        or len(result.stdout) > 100
    )
