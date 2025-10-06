"""Integration tests for CLI custom date range functionality."""

import os
import subprocess
import sys
from datetime import datetime, timedelta


def test_cli_custom_date_range():
    """
    Acceptance Criteria: When I run `aw-narrator --from "2024-09-15" --to "2024-09-18"`,
    Then I should get a narrative covering the entire specified period.
    """
    # Given: Custom date range flags
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    # Use dates that are recent enough to potentially have data
    yesterday = datetime.now() - timedelta(days=1)
    two_days_ago = datetime.now() - timedelta(days=2)

    from_date = two_days_ago.strftime("%Y-%m-%d")
    to_date = yesterday.strftime("%Y-%m-%d")

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--from",
            from_date,
            "--to",
            to_date,
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: I run the command with custom date range
    # Then: It should succeed
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: The output should indicate custom date range processing
    output = result.stdout.lower()
    assert (
        "from" in output
        or "to" in output
        or "range" in output
        or from_date in result.stdout
    )

    # And: Should generate a narrative
    assert "#" in result.stdout or "**" in result.stdout
    assert len(result.stdout) > 100, "Should generate substantial output"


def test_cli_date_range_with_real_data():
    """
    Acceptance Criteria: Custom date ranges should work with ActivityWatch data.
    """
    # Given: Custom date range (always uses ActivityWatch)
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    # Use a small recent date range
    yesterday = datetime.now() - timedelta(days=1)
    from_date = yesterday.strftime("%Y-%m-%d")
    to_date = yesterday.strftime("%Y-%m-%d")  # Same day range

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--from",
            from_date,
            "--to",
            to_date,
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )

    # When: I run date range (always uses ActivityWatch)
    # Then: It should process successfully
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: Should indicate ActivityWatch usage
    output = result.stdout.lower()
    assert "activitywatch" in output or "connecting to" in output

    # And: Should mention the date range
    assert from_date in result.stdout or "range" in output


def test_cli_date_range_validation():
    """
    Acceptance Criteria: Invalid date ranges should show helpful error messages.
    """
    # Given: Invalid date format
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--from",
            "invalid-date",
            "--to",
            "2024-09-18",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: I use invalid date format
    # Then: It should show helpful error message
    assert result.returncode != 0, "Should fail with invalid date"

    # And: Error message should be helpful
    error_output = (result.stdout + result.stderr).lower()
    assert (
        "date" in error_output or "format" in error_output or "invalid" in error_output
    )


def test_cli_date_range_help_documentation():
    """
    Acceptance Criteria: Help should document the --from and --to flags.
    """
    # Given: The CLI help system
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.app", "--help"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )

    # When: I request help
    # Then: It should document the date range flags
    assert result.returncode == 0
    output = result.stdout.lower()
    assert "--from" in output and "--to" in output


def test_cli_date_range_logical_order():
    """
    Acceptance Criteria: Should handle when 'from' date is after 'to' date.
    """
    # Given: Dates in wrong order
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    yesterday = datetime.now() - timedelta(days=1)
    two_days_ago = datetime.now() - timedelta(days=2)

    from_date = yesterday.strftime("%Y-%m-%d")  # Later date
    to_date = two_days_ago.strftime("%Y-%m-%d")  # Earlier date

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--from",
            from_date,
            "--to",
            to_date,
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: I use dates in wrong order
    # Then: It should either swap them or show an error
    if result.returncode != 0:
        # Error handling approach
        error_output = (result.stdout + result.stderr).lower()
        assert (
            "date" in error_output or "order" in error_output or "range" in error_output
        )
    else:
        # Auto-correction approach - should succeed
        assert len(result.stdout) > 50, "Should generate output if auto-corrected"


def test_cli_date_range_with_output_file():
    """
    Acceptance Criteria: Date ranges should work with file output.
    """
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as temp_dir:
        # Given: Date range and output file
        output_file = Path(temp_dir) / "date-range-report.md"
        env = os.environ.copy()
        # Inherit full environment including Nix packages

        yesterday = datetime.now() - timedelta(days=1)
        from_date = yesterday.strftime("%Y-%m-%d")
        to_date = yesterday.strftime("%Y-%m-%d")

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "aw_narrator.cli.app",
                "--from",
                from_date,
                "--to",
                to_date,
                "--output",
                str(output_file),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )

        # When: I use date range with file output
        # Then: It should create the file successfully
        assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"
        assert output_file.exists(), "Output file should be created"

        # And: File should contain narrative
        content = output_file.read_text()
        assert len(content) > 100, "File should contain substantial content"
