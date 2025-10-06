"""Integration tests for CLI file output functionality."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path


def test_cli_save_to_file():
    """
    Acceptance Criteria: When I run `aw-narrator --output weekly-report.md`,
    Then the narrative should be saved to the specified file.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given: A temporary directory and output file
        output_file = Path(temp_dir) / "test-report.md"
        env = os.environ.copy()
        # Inherit full environment including Nix packages

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "aw_narrator.cli.app",
                "--output",
                str(output_file),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )

        # When: I run the command with output flag
        # Then: It should succeed
        assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

        # And: The file should be created
        assert output_file.exists(), f"Output file {output_file} should be created"

        # And: The file should contain valid markdown
        content = output_file.read_text()
        assert len(content) > 100, "File should contain substantial content"
        assert (
            "#" in content or "**" in content
        ), "File should contain markdown formatting"

        # And: Should indicate file was saved
        output = result.stdout.lower()
        assert (
            "saved" in output
            or "written" in output
            or str(output_file) in result.stdout
        )


def test_cli_file_output_with_real_data():
    """
    Acceptance Criteria: File output should work with real ActivityWatch data.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given: Real data and output file
        output_file = Path(temp_dir) / "real-data-report.md"
        env = os.environ.copy()
        # Inherit full environment including Nix packages

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "aw_narrator.cli.app",
                "--last-hours",
                "1",
                "--output",
                str(output_file),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
            env=env,
        )

        # When: I save real data to file
        # Then: It should succeed
        assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

        # And: File should contain real data
        content = output_file.read_text()
        assert "activities" in content.lower()
        assert len(content) > 50, "Should contain real activity narrative"


def test_cli_file_output_with_lmstudio():
    """
    Acceptance Criteria: File output should work with LMStudio generation.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given: LMStudio provider and output file
        output_file = Path(temp_dir) / "lmstudio-report.md"
        env = os.environ.copy()
        # Inherit full environment including Nix packages

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "aw_narrator.cli.app",
                "--last-minutes",
                "30",
                "--llm-provider",
                "lmstudio",
                "--output",
                str(output_file),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,  # LLM generation takes time
            env=env,
        )

        # When: I save LMStudio-generated narrative to file
        # Then: It should succeed
        assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

        # And: File should contain AI-generated content
        content = output_file.read_text()
        assert len(content) > 200, "LMStudio should generate substantial content"
        # Should not be mock response
        assert (
            "Daily Activity Summary" not in content
            or "Morning Development" not in content
        )


def test_cli_file_output_overwrite_confirmation():
    """
    Acceptance Criteria: Existing files should be overwritten with confirmation.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given: An existing file
        output_file = Path(temp_dir) / "existing-report.md"
        output_file.write_text("# Existing Content\nThis will be overwritten")

        env = os.environ.copy()
        # Inherit full environment including Nix packages

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "aw_narrator.cli.app",
                "--output",
                str(output_file),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )

        # When: I try to save to existing file
        # Then: It should succeed (overwrite)
        assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

        # And: File should be overwritten with new content
        content = output_file.read_text()
        assert "Existing Content" not in content, "File should be overwritten"
        assert len(content) > 100, "Should contain new narrative"


def test_cli_file_output_help_documentation():
    """
    Acceptance Criteria: Help should document the --output flag.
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
    # Then: It should document the output flag
    assert result.returncode == 0
    output = result.stdout.lower()
    assert "--output" in output or "save" in output or "file" in output


def test_cli_file_output_creates_directories():
    """
    Acceptance Criteria: Should create parent directories if they don't exist.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        # Given: A nested path that doesn't exist
        output_file = Path(temp_dir) / "reports" / "2024" / "september" / "test.md"
        env = os.environ.copy()
        # Inherit full environment including Nix packages

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "aw_narrator.cli.app",
                "--output",
                str(output_file),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )

        # When: I save to a nested path
        # Then: It should create the directories and succeed
        assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

        # And: The nested directories should be created
        assert output_file.parent.exists(), "Parent directories should be created"
        assert output_file.exists(), "Output file should be created"
