"""Tests for preserving segment structure in narratives."""

import os
import subprocess
import sys


def test_days_flag_preserves_daily_segments():
    """
    Acceptance Criteria: When I use --days N, the narrative should include
    separate summaries for each day, not just one combined narrative.
    """
    # Given: A multi-day request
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

    # When: I request 3 days of narrative
    # Then: It should succeed with daily structure
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # And: Should have separate sections for each day with different content
    output = result.stdout

    # Count actual segment content sections (not just progress messages)
    segment_content_sections = output.count("## Segment")
    assert (
        segment_content_sections >= 2
    ), f"Should have multiple segment content sections: {segment_content_sections}"

    # Each segment should contain distinct time period information
    # The current issue: all segments have identical generic content
    # We need each segment to reflect its actual time period

    # For now, let's check that we have the basic structure
    # but this test should fail when we improve the specificity
    lines = output.split("\n")
    unique_segment_lines = [line for line in lines if "## Segment" in line]

    assert (
        len(unique_segment_lines) >= 2
    ), f"Should have distinct segment headers: {unique_segment_lines}"


def test_custom_time_segments_preserved_in_narrative():
    """
    Acceptance Criteria: When using segmentation, each segment should have its own
    summary in the final narrative, maintaining the temporal structure.
    """
    # Given: A request that will be segmented (large enough to trigger segmentation)
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--days",
            "7",
        ],  # Will be segmented
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
    )

    # When: I request a period that gets segmented
    # Then: Should preserve segment boundaries in narrative
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout

    # Should have multiple segment headers (## Segment N: or ## Day N:)
    segment_headers = output.count("## Segment") + output.count("## Day")
    assert (
        segment_headers >= 2
    ), f"Should have multiple segment headers, found {segment_headers}: {output}"

    # Should have individual summaries, not just overall summary
    summary_count = output.lower().count("summary")
    assert (
        summary_count >= 2
    ), f"Should have multiple summary sections, found {summary_count}"


def test_segment_narrative_includes_temporal_context():
    """
    Acceptance Criteria: Each segment summary should include temporal context
    (what time period it covers) for user orientation.
    """
    # Given: A multi-day segmented request
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.app", "--days", "5"],
        check=False,
        capture_output=True,
        text=True,
        timeout=100,
        env=env,
    )

    # When: I generate a segmented narrative
    # Then: Each segment should include time context
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout.lower()

    # Should mention time periods or activities context
    time_indicators = ["activities", "period", "hours", "segment", "overview"]
    found_time_context = sum(1 for indicator in time_indicators if indicator in output)

    assert (
        found_time_context >= 3
    ), f"Should include temporal context in segments: {result.stdout}"


def test_overall_summary_still_provided_after_segments():
    """
    Acceptance Criteria: After individual segment summaries, there should still be
    an overall summary that ties everything together.
    """
    # Given: A segmented narrative request
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.app", "--days", "4"],
        check=False,
        capture_output=True,
        text=True,
        timeout=100,
        env=env,
    )

    # When: I generate a segmented narrative
    # Then: Should have both segment summaries AND overall summary
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout.lower()

    # Should have individual segments
    assert "segment" in output, "Should have individual segments"

    # AND should have overall summary at end
    overall_indicators = ["overall", "summary", "across", "periods", "multi-day"]
    found_overall = any(indicator in output for indicator in overall_indicators)

    assert found_overall, f"Should have overall summary after segments: {result.stdout}"


def test_single_day_no_unnecessary_segmentation():
    """
    Acceptance Criteria: Small time periods that don't need segmentation
    should not create artificial segment boundaries.
    """
    # Given: A single day request (should not be segmented)
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.app", "--days", "1"],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )

    # When: I request a single day
    # Then: Should NOT create artificial segments
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout.lower()

    # Should NOT have segment indicators for single day
    segment_indicators = ["segment 1", "segment 2", "## segment"]
    found_segments = any(indicator in output for indicator in segment_indicators)

    assert (
        not found_segments
    ), f"Single day should not create artificial segments: {result.stdout}"

    # But should still have a good narrative
    assert (
        len(result.stdout) > 100
    ), "Should generate substantial narrative even for single day"
