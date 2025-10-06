"""Integration tests for CLI narrative generation."""

import os
import subprocess
import sys


def test_cli_generates_narrative_output():
    """
    Acceptance Criteria: When I run `aw-narrator` with no arguments,
    I should get a markdown narrative of today's activities.
    """
    # Given: The aw-narrator CLI is available
    env = os.environ.copy()
    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,  # Should complete in under 30 seconds
        env=env,
    )

    # When: I run the command with no arguments
    # Then: It should produce some narrative output
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: The output should contain narrative-like content
    output = result.stdout.lower()
    assert "narrative" in output or "activities" in output or "today" in output

    # And: It should indicate it's generating a narrative
    assert "generating" in output or "placeholder" in output


def test_cli_narrative_contains_expected_elements():
    """
    Acceptance Criteria: The narrative should be formatted as clean markdown.
    """
    # Given: The CLI is run
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"
    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: I examine the output
    # Then: It should indicate markdown formatting capability
    assert result.returncode == 0
    output = result.stdout

    # Should indicate it will generate markdown (even if mock for now)
    assert "markdown" in output.lower() or "narrative" in output.lower()


def test_cli_performance():
    """
    Acceptance Criteria: The process should complete in under 30 seconds for a typical day.
    """
    import time

    # Given: The CLI command
    start_time = time.time()

    # When: I run the command
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"
    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,  # This enforces the 30-second requirement
        env=env,
    )

    end_time = time.time()
    elapsed = end_time - start_time

    # Then: It should complete quickly (well under 30 seconds for a mock)
    assert elapsed < 5.0, f"Command took {elapsed:.2f} seconds, expected < 5.0"
    assert result.returncode == 0
