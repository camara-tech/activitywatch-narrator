"""Tests for segment-specific content in narratives."""

import os
import subprocess
import sys


def test_segments_contain_different_specific_content():
    """
    Acceptance Criteria: Each segment should contain activities and summaries
    specific to its time period, not identical generic content.
    """
    # Given: A multi-day request that will be segmented
    # Inherit the full environment including Nix packages
    env = os.environ.copy()

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.app", "--days", "4"],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
    )

    # When: I request multiple days
    # Then: It should succeed
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout

    # Extract segment content sections (new format has date/time headers)
    lines = output.split("\n")
    segment_starts = [
        i for i, line in enumerate(lines) if "Activities (" in line and "##" in line
    ]

    assert (
        len(segment_starts) >= 2
    ), f"Should have multiple segments, found {len(segment_starts)}"

    # Extract content from each segment
    segment_contents = []
    for i, start_idx in enumerate(segment_starts):
        # Find end of this segment (next segment or overall summary)
        if i + 1 < len(segment_starts):
            end_idx = segment_starts[i + 1]
        else:
            # Find "## Overall Summary" or end of narrative
            end_idx = len(lines)
            for j in range(start_idx, len(lines)):
                if "## Overall" in lines[j]:
                    end_idx = j
                    break

        segment_content = "\n".join(lines[start_idx:end_idx])
        segment_contents.append(segment_content)

    # Check that segments have different content (not identical)
    if len(segment_contents) >= 2:
        first_segment = segment_contents[0]
        second_segment = segment_contents[1]

        # This should FAIL with current implementation because all segments
        # contain identical generic "Today I engaged in various productive activities"

        # Remove headers and whitespace for comparison
        first_content = first_segment.replace(
            "## Segment 1: Activities Overview", ""
        ).strip()
        second_content = second_segment.replace(
            "## Segment 2: Activities Overview", ""
        ).strip()

        # They should be different (this will fail with current implementation)
        assert first_content != second_content, (
            f"Segments should have different content specific to their time periods.\n"
            f"Segment 1 content: {first_content[:200]}...\n"
            f"Segment 2 content: {second_content[:200]}..."
        )


def test_segment_headers_include_time_context():
    """
    Acceptance Criteria: Segment headers should include temporal context
    like "Day 1 (Morning)", "Hours 0-4", etc., not just "Segment N".
    """
    # Given: A segmented request
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "aw_narrator.cli.app",
            "--days",
            "7",
        ],  # Will definitely segment
        check=False,
        capture_output=True,
        text=True,
        timeout=150,
        env=env,
    )

    # When: I check segment headers
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    output = result.stdout
    lines = output.split("\n")
    segment_headers = [line for line in lines if "## Segment" in line]

    # Current headers are like "## Segment 1: Activities Overview"
    # Better headers would be "## Day 1: Morning Activities" or "## Hours 0-24"

    # This test should FAIL because we need more descriptive headers
    for header in segment_headers:
        # Check if header contains temporal context beyond just "Segment N"
        has_time_context = any(
            word in header.lower()
            for word in ["day", "morning", "afternoon", "evening", "hours", "period"]
        )

        assert (
            has_time_context
        ), f"Segment header should include time context: '{header}'"


def test_segments_reflect_actual_activity_distribution():
    """
    Acceptance Criteria: If Segment 1 has 401 activities and Segment 2 has 26 activities,
    the narratives should reflect this difference in activity levels.
    """
    # Given: A segmented request where we know activity distribution varies
    env = os.environ.copy()
    # Inherit full environment including Nix packages

    result = subprocess.run(
        [sys.executable, "-m", "aw_narrator.cli.app", "--days", "5"],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
    )

    # When: I analyze the narrative content
    assert result.returncode == 0, f"Command failed with stderr: {result.stderr}"

    # Extract processing messages to understand activity distribution
    processing_lines = [
        line for line in result.stdout.split("\n") if "activities," in line
    ]

    if len(processing_lines) >= 2:
        # Current implementation shows e.g.:
        # "Processing segment 1/3 (401 activities, 24.0h)"
        # "Processing segment 2/3 (26 activities, 48.0h)"

        # The narratives should reflect these differences
        # Segment with 401 activities should sound "busy"
        # Segment with 26 activities should sound "light" or mention fewer activities

        # This will FAIL because current implementation generates identical content
        # regardless of actual activity counts

        output = result.stdout
        segment_contents = []
        lines = output.split("\n")

        # Find segments in narrative (not processing messages)
        for line in lines:
            if "## Segment" in line:
                # For this test, we expect narrative content to vary based on activity count
                # The failure will highlight that we need activity-count-aware narratives
                pass

        # This assertion will fail, highlighting the need for activity-aware narratives
        busy_indicators = ["busy", "active", "many", "numerous", "extensive"]
        light_indicators = ["quiet", "light", "few", "minimal", "brief"]

        has_activity_variation = any(
            word in output.lower() for word in busy_indicators + light_indicators
        )

        assert has_activity_variation, (
            "Narrative should reflect varying activity levels across segments "
            "(busy periods vs quiet periods)"
        )
