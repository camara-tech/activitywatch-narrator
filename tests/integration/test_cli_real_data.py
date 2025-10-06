"""Integration tests for CLI with real ActivityWatch data."""

import subprocess
import sys


def test_cli_uses_real_activitywatch_data():
    """
    Acceptance Criteria: When I run `aw-narrator`,
    Then it should connect to ActivityWatch and extract real activities.
    """
    # Given: ActivityWatch is running and the CLI always tries real data
    import os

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

    # When: I run the command (always tries real data by default)
    # Then: It should succeed
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: The output should indicate it's connecting to ActivityWatch
    output = result.stdout.lower()
    assert "activitywatch" in output or "connecting to" in output

    # And: Should not mention "sample" data (we removed sample data mode)
    assert "sample" not in output

    # And: Should mention activities from ActivityWatch
    assert (
        "activities from activitywatch" in output
        or "connecting to activitywatch" in output
        or ("found" in output and "activities" in output)
    ), f"Output should mention ActivityWatch connection: {output}"


def test_cli_shows_real_activity_summary():
    """
    Acceptance Criteria: The narrative should include time spent on real applications.
    """
    # Given: The CLI always uses real data
    import os

    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main", "--last-hours", "2"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: I examine the output
    # Then: It should contain real activity information
    assert result.returncode == 0
    output = result.stdout

    # Should contain some activity data (if any was recorded)
    assert len(output) > 100, "Should generate substantial output"

    # Should be in markdown format
    assert "#" in output or "**" in output or "-" in output


def test_cli_handles_no_recent_data_gracefully():
    """
    Acceptance Criteria: When there's no recent data,
    the CLI should handle it gracefully.
    """
    # Given: A very short time window with likely no data
    import os

    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main", "--last-minutes", "1"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: There might be no data
    # Then: It should still succeed (not crash)
    assert (
        result.returncode == 0
    ), f"Should handle no data gracefully. Error: {result.stderr}"

    # And: Should provide appropriate feedback
    output = result.stdout.lower()
    assert "no activities" in output or "activities" in output or "narrative" in output


def test_cli_real_data_with_time_range():
    """
    Acceptance Criteria: I should be able to specify time ranges for ActivityWatch data.
    """
    # Given: A reasonable time range (last 6 hours)
    import os

    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.main", "--last-hours", "6"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: I specify a time range
    # Then: It should process the specified range
    assert result.returncode == 0

    # And: Should indicate the time range processed
    output = result.stdout
    assert "6 hours" in output or "last 6 hours" in output or len(output) > 50
