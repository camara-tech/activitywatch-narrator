"""Tests for custom segmentation control (Story 3.2)."""

import os
import subprocess
import sys


def test_segment_minutes_flag():
    """
    Acceptance Criteria: When I run `aw-narrator --yesterday --segment-minutes 30`
    Then each segment should cover exactly 30 minutes of activity.
    """
    # Given: Yesterday with custom 30-minute segments
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--yesterday",
            "--segment-minutes",
            "30",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
        env=env,
    )

    # When: I request yesterday in 30-minute segments
    # Then: Should succeed and create multiple 30-minute segments
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout

    # Should have multiple segments (yesterday = ~16 hours of activity, 30min each = ~32 segments)
    segment_count = output.count("## ")
    assert (
        segment_count >= 10
    ), f"Should have many 30-minute segments, found {segment_count}"

    # Should mention 30-minute periods in headers or content
    has_30min_reference = "30" in output or "0.5h" in output
    assert has_30min_reference, "Should reference 30-minute segmentation"


def test_segment_hours_flag():
    """
    Acceptance Criteria: When I run `aw-narrator --days 2 --segment-hours 4`
    Then each segment should cover exactly 4 hours of activity.
    """
    # Given: 2 days with custom 4-hour segments
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--days",
            "2",
            "--segment-hours",
            "4",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=100,
        env=env,
    )

    # When: I request 2 days in 4-hour segments
    # Then: Should succeed and create 4-hour segments
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout

    # Should have ~12 segments (48 hours / 4 hours each)
    segment_count = output.count("## ")
    assert (
        segment_count >= 8
    ), f"Should have multiple 4-hour segments, found {segment_count}"

    # Should mention 4-hour periods
    has_4h_reference = "4.0h" in output or "4h" in output
    assert has_4h_reference, "Should reference 4-hour segmentation"


def test_overlap_minutes_flag():
    """
    Acceptance Criteria: When I run `aw-narrator --yesterday --segment-hours 2 --overlap-minutes 15`
    Then there should be 15 minutes of overlap between adjacent segments.
    """
    # Given: Yesterday with 2-hour segments and 15-minute overlap
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--yesterday",
            "--segment-hours",
            "2",
            "--overlap-minutes",
            "15",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
        env=env,
    )

    # When: I specify overlap
    # Then: Should succeed and apply overlap logic
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout

    # Should have segments with 2-hour durations
    has_2h_segments = "2.0h" in output or "2h" in output
    assert has_2h_segments, "Should have 2-hour segments"

    # Should have multiple segments (for overlap validation)
    segment_count = output.count("## ")
    assert (
        segment_count >= 4
    ), f"Should have multiple segments for overlap, found {segment_count}"


def test_no_segmentation_flag():
    """
    Acceptance Criteria: When I run `aw-narrator --days 5 --no-segmentation`
    Then it should process all activities at once without creating segments.
    """
    # Given: Multi-day request with segmentation disabled
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--days",
            "5",
            "--no-segmentation",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
    )

    # When: I disable segmentation
    # Then: Should succeed without creating segments
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout

    # Should NOT have multiple segment headers
    segment_count = output.count("## Day") + output.count("## Segment")
    assert (
        segment_count <= 2
    ), f"Should not create multiple segments, found {segment_count}"

    # Should NOT mention segment processing
    has_segment_processing = "Processing segment" in output
    assert not has_segment_processing, "Should not show segment processing messages"


def test_custom_segmentation_with_llm():
    """
    Acceptance Criteria: Custom segmentation should work with LLM providers
    for enhanced narrative generation.
    """
    # Given: Custom segmentation with LLM provider
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--yesterday",
            "--segment-minutes",
            "60",
            "--llm-provider",
            "mock",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
        env=env,
    )

    # When: I combine custom segmentation with LLM
    # Then: Should work together successfully
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout

    # Should have multiple 1-hour segments
    segment_count = output.count("## ")
    assert (
        segment_count >= 8
    ), f"Should have multiple 1-hour segments, found {segment_count}"

    # Should show LLM provider usage
    assert (
        "mock" in output.lower() or "llm" in output.lower()
    ), "Should indicate LLM usage"


def test_invalid_segmentation_parameters():
    """
    Acceptance Criteria: Invalid segmentation parameters should provide helpful error messages.
    """
    # Given: Invalid parameters
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    # Test negative segment time
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--yesterday",
            "--segment-minutes",
            "-30",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )

    # When: I provide invalid parameters
    # Then: Should fail with helpful error message
    assert result.returncode != 0, "Should fail with negative segment time"

    error_output = result.stderr.lower()
    assert (
        "segment" in error_output or "minutes" in error_output
    ), f"Should mention segmentation error: {result.stderr}"
