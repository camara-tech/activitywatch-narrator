"""Integration tests for CLI yesterday functionality."""

import os
import subprocess
import sys


def test_cli_yesterday_flag():
    """
    Acceptance Criteria: When I run `aw-narrator --yesterday`,
    Then I should get a complete narrative covering yesterday from 00:00 to 23:59.
    """
    # Given: The CLI supports yesterday flag
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main", "--yesterday"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: I run the command with yesterday flag
    # Then: It should succeed
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: The output should indicate it's processing yesterday's data
    output = result.stdout.lower()
    assert "yesterday" in output or "24 hours" in output or "1 day" in output

    # And: Should generate a narrative
    assert "#" in result.stdout or "**" in result.stdout
    assert len(result.stdout) > 100, "Should generate substantial output"


def test_cli_yesterday_with_real_data():
    """
    Acceptance Criteria: Yesterday functionality should work with ActivityWatch data.
    """
    # Given: The CLI with yesterday flag (always uses ActivityWatch)
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main", "--yesterday"],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )

    # When: I run yesterday (always uses ActivityWatch)
    # Then: It should process successfully
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: Should indicate ActivityWatch usage
    output = result.stdout.lower()
    assert "activitywatch" in output or "connecting to" in output

    # And: Should mention yesterday's time range
    assert "yesterday" in output or "24 hours" in output


def test_cli_yesterday_with_lmstudio():
    """
    Acceptance Criteria: Yesterday functionality should work with LMStudio provider.
    """
    # Given: The CLI with yesterday flag and LMStudio
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.main",
            "--yesterday",
            "--llm-provider",
            "lmstudio",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,  # LLM generation takes time
        env=env,
    )

    # When: I run yesterday with LMStudio
    # Then: It should generate AI narratives for yesterday
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: Should indicate LMStudio usage
    output = result.stdout.lower()
    assert "lmstudio" in output

    # And: Should mention yesterday
    assert "yesterday" in output


def test_cli_yesterday_help_documentation():
    """
    Acceptance Criteria: Help should document the --yesterday flag.
    """
    # Given: The CLI help system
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
    # Then: It should document the yesterday flag
    assert result.returncode == 0
    output = result.stdout.lower()
    assert "--yesterday" in output or "yesterday" in output
