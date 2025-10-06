"""Tests for Click-based CLI implementation."""

import os
import subprocess
import sys
from pathlib import Path

import pytest


def test_click_cli_basic_execution():
    """Test that Click CLI can be executed without arguments."""
    # Skip for now due to Nix environment issues
    # TODO: Fix subprocess environment to include Click properly
    pytest.skip("Skipping Click CLI test until environment issues resolved")


def test_click_cli_help():
    """Test Click CLI help system."""
    # Given: The Click CLI
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.click_main", "--help"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )

    # When: I request help
    # Then: Should show comprehensive help with all options
    assert result.returncode == 0
    assert "Usage:" in result.stdout
    assert "--yesterday" in result.stdout
    assert "--days" in result.stdout
    assert "--weeks" in result.stdout
    assert "--segment-minutes" in result.stdout
    assert "--llm-provider" in result.stdout


def test_click_cli_time_options():
    """Test Click CLI time range options."""
    time_options = [
        ["--yesterday"],
        ["--days", "3"],
        ["--weeks", "1"],
        ["--hours", "2"],
        ["--date", "2024-09-20"],
        ["--from", "2024-09-15", "--to", "2024-09-16"],
    ]

    env = os.environ.copy()
    # Inherit full environment including Nix packages

    for options in time_options:
        # Given: Various time range options
        result = subprocess.run(
            [sys.executable, "-m", "aw_narrator.cli.click_main"] + options,
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
            env=env,
        )

        # When: I run with time options
        # Then: Should execute successfully
        assert result.returncode == 0, f"Failed with options {options}: {result.stderr}"
        assert "Activity" in result.stdout or "Narrative" in result.stdout


def test_click_cli_segmentation_options():
    """Test Click CLI segmentation options."""
    segmentation_options = [
        ["--yesterday", "--segment-minutes", "30"],
        ["--days", "2", "--segment-hours", "2"],
        ["--hours", "4", "--overlap-minutes", "5"],
        ["--days", "3", "--no-segmentation"],
    ]

    env = os.environ.copy()
    # Inherit full environment including Nix packages

    for options in segmentation_options:
        # Given: Various segmentation options
        result = subprocess.run(
            [sys.executable, "-m", "aw_narrator.cli.click_main"] + options,
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
            env=env,
        )

        # When: I run with segmentation options
        # Then: Should execute successfully
        assert result.returncode == 0, f"Failed with options {options}: {result.stderr}"


def test_click_cli_output_option():
    """Test Click CLI file output option."""
    # Given: Output file option
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    output_file = "/tmp/test_click_output.md"

    # Clean up any existing file
    if Path(output_file).exists():
        Path(output_file).unlink()

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.click_main",
            "--hours",
            "1",
            "--output",
            output_file,
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: I specify output file
    # Then: Should create the file with narrative content
    assert result.returncode == 0, f"Command failed: {result.stderr}"
    assert Path(output_file).exists(), "Output file should be created"

    # And file should contain narrative content
    content = Path(output_file).read_text()
    assert len(content) > 100, "Output file should contain substantial content"
    assert "#" in content, "Output should be markdown formatted"

    # Clean up
    Path(output_file).unlink()


def test_click_cli_llm_provider_options():
    """Test Click CLI LLM provider options."""
    # Given: LLM provider options
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    # Test simple provider (default)
    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.click_main", "--hours", "1"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    assert result.returncode == 0

    # Test LMStudio provider (won't connect but should parse correctly)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.click_main",
            "--hours",
            "1",
            "--llm-provider",
            "lmstudio",
            "--llm-timeout",
            "5",  # Short timeout since LMStudio won't be running
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # Should still work (will fallback gracefully if LMStudio unavailable)
    assert result.returncode == 0


def test_click_cli_version():
    """Test Click CLI version option."""
    # Given: The Click CLI
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.click_main", "--version"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )

    # When: I request version
    # Then: Should show version information
    assert result.returncode == 0
    assert "version" in result.stdout.lower()


def test_click_cli_error_handling():
    """Test Click CLI error handling for invalid options."""
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    # Test invalid date format
    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.click_main", "--date", "invalid-date"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )

    # Should fail with clear error message
    assert result.returncode != 0
    assert "Invalid value" in result.stderr or "Error" in result.stderr

    # Test conflicting options
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.click_main",
            "--segment-hours",
            "2",
            "--segment-minutes",
            "30",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )

    # Should fail with clear error about conflicting options
    assert result.returncode != 0
    assert "cannot" in result.stderr.lower() or "conflict" in result.stderr.lower()


def test_click_cli_comprehensive_command():
    """Test Click CLI with comprehensive combination of options."""
    # Given: Complex command with multiple options
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    output_file = "/tmp/test_click_comprehensive.md"
    if Path(output_file).exists():
        Path(output_file).unlink()

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.click_main",
            "--days",
            "2",
            "--segment-hours",
            "4",
            "--overlap-minutes",
            "10",
            "--llm-provider",
            "simple",
            "--output",
            output_file,
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
        env=env,
    )

    # When: I run comprehensive command
    # Then: Should execute successfully with all options working together
    assert result.returncode == 0, f"Comprehensive command failed: {result.stderr}"
    assert Path(output_file).exists(), "Output file should be created"

    content = Path(output_file).read_text()
    assert len(content) > 200, "Should generate substantial content"

    # Clean up
    Path(output_file).unlink()
