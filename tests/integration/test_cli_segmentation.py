"""Integration tests for CLI segmentation functionality."""

import os
import subprocess
import sys


def test_cli_days_flag_basic():
    """
    Acceptance Criteria: When I run `aw-narrator --days 7`,
    Then the tool should automatically segment the data into manageable chunks.
    """
    # Given: The CLI supports --days flag for multi-day segmentation
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.app", "--days", "7"],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )

    # When: I request 7 days of narrative
    # Then: It should succeed
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: The output should indicate segmentation is happening
    output = result.stdout.lower()
    assert "7 days" in output or "week" in output or "segment" in output

    # And: Should generate a narrative
    assert "#" in result.stdout or "**" in result.stdout
    assert len(result.stdout) > 100, "Should generate substantial output"


def test_cli_days_flag_with_segmentation_indicators():
    """
    Acceptance Criteria: Each segment should have slight overlap to maintain narrative continuity,
    And I should see progress indicators for long-running operations.
    """
    # Given: A multi-day request that will require segmentation
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.app", "--days", "3"],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
        env=env,
    )

    # When: I request multiple days
    # Then: It should show progress or segmentation information
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: Should indicate segmentation is occurring
    output = result.stdout.lower()
    progress_indicators = ["processing", "segment", "day", "generating", "progress"]
    assert any(
        indicator in output for indicator in progress_indicators
    ), f"Should show progress indicators: {result.stdout}"


def test_cli_days_flag_seamless_narrative():
    """
    Acceptance Criteria: The final narrative should seamlessly combine all segments.
    """
    # Given: A multi-day narrative request
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.app", "--days", "2"],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )

    # When: I generate a multi-day narrative
    # Then: The result should be a cohesive narrative
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: Should be formatted as clean markdown
    output = result.stdout
    assert "#" in output, "Should contain markdown headers"

    # And: Should mention multiple days or time periods
    output_lower = output.lower()
    time_indicators = ["day", "days", "period", "over", "across", "during"]
    assert any(
        indicator in output_lower for indicator in time_indicators
    ), "Should reference multiple time periods"

    # And: Should be substantial (combined segments)
    assert len(output) > 200, "Combined narrative should be substantial"


def test_cli_days_flag_with_file_output():
    """
    Acceptance Criteria: Segmentation should work with file output.
    """
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as temp_dir:
        # Given: Days flag with file output
        output_file = Path(temp_dir) / "weekly-segmented-report.md"
        env = os.environ.copy()
        # Inherit full environment including Nix packages

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "aw_narrator.cli.app",
                "--days",
                "3",
                "--output",
                str(output_file),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=90,
            env=env,
        )

        # When: I use segmentation with file output
        # Then: It should create the file successfully
        assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"
        assert output_file.exists(), "Output file should be created"

        # And: File should contain segmented narrative
        content = output_file.read_text()
        assert len(content) > 200, "File should contain substantial segmented content"
        assert "#" in content, "File should contain markdown formatting"


def test_cli_days_flag_help_documentation():
    """
    Acceptance Criteria: Help should document the --days flag.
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
    # Then: It should document the days flag
    assert result.returncode == 0
    output = result.stdout.lower()
    assert "--days" in output and ("day" in output or "multi" in output)


def test_cli_days_flag_with_lmstudio():
    """
    Acceptance Criteria: Segmentation should work with LMStudio LLM provider.
    """
    # Given: Days flag with LMStudio provider
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--days",
            "2",
            "--llm-provider",
            "lmstudio",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=150,  # LLM + segmentation takes time
        env=env,
    )

    # When: I use segmentation with LMStudio
    # Then: It should generate AI narratives for multiple segments
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: Should indicate LMStudio usage
    output = result.stdout.lower()
    assert "lmstudio" in output

    # And: Should show multi-day processing
    assert "days" in output or "segment" in output


def test_cli_days_validation():
    """
    Acceptance Criteria: Invalid days values should show helpful error messages.
    """
    # Given: Invalid days value
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.app", "--days", "invalid"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: I use invalid days value
    # Then: It should show helpful error message
    assert result.returncode != 0, "Should fail with invalid days value"

    # And: Error message should be helpful
    error_output = (result.stdout + result.stderr).lower()
    assert (
        "days" in error_output or "invalid" in error_output or "number" in error_output
    )
