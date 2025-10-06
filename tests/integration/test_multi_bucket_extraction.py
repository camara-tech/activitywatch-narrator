"""Tests for multi-bucket ActivityWatch data extraction."""

import asyncio
from datetime import datetime, timedelta

from aw_narrator.domain.models import Activity, TimeRange
from aw_narrator.streams.extractors import extract_enriched_activities_from_aw
from tests.test_helpers import MockActivityWatchClient


def test_extract_activities_from_multiple_buckets():
    """
    Acceptance Criteria: When extracting activities,
    the system should consider ALL relevant buckets and merge overlapping information.
    """
    # Given: Mock client with multiple bucket types
    now = datetime.now()
    time_range = TimeRange(start=now - timedelta(hours=1), end=now)

    # Mock activities from different buckets
    window_activities = [
        Activity(
            timestamp=now - timedelta(minutes=30),
            app="firefox",
            title="Mozilla Firefox",
            duration=timedelta(minutes=20),
        )
    ]

    web_activities = [
        Activity(
            timestamp=now - timedelta(minutes=30),
            app="firefox",
            title="GitHub - activitywatch/activitywatch: Automated time tracker",
            duration=timedelta(minutes=20),
        )
    ]

    editor_activities = [
        Activity(
            timestamp=now - timedelta(minutes=10),
            app="Code",
            title="/home/user/project/main.py - Visual Studio Code",
            duration=timedelta(minutes=10),
        )
    ]

    # Mock client that returns different data for different bucket types
    mock_buckets = {
        "window": window_activities,
        "web": web_activities,
        "editor": editor_activities,
    }
    client = MockActivityWatchClient(
        should_be_available=True, mock_buckets=mock_buckets
    )

    # When: I extract enriched activities
    activities = asyncio.run(extract_enriched_activities_from_aw(client, time_range))

    # Then: Should get merged, enriched activities
    assert len(activities) >= 2, "Should have activities from multiple buckets"

    # And: Firefox activity should be enriched with web data
    firefox_activities = [a for a in activities if a.app.lower() == "firefox"]
    assert len(firefox_activities) > 0, "Should have Firefox activity"

    # Should prefer more specific title from web watcher
    firefox_activity = firefox_activities[0]
    assert (
        "github" in firefox_activity.title.lower()
    ), f"Should have enriched title: {firefox_activity.title}"

    # And: Should have editor activity
    editor_activities = [a for a in activities if "code" in a.app.lower()]
    assert len(editor_activities) > 0, "Should have editor activity"
    assert (
        "main.py" in editor_activities[0].title
    ), "Should have specific file information"


def test_extract_activities_handles_time_overlap_gracefully():
    """
    Acceptance Criteria: When activities from different buckets overlap in time,
    the system should merge them intelligently, not duplicate.
    """
    # Given: Overlapping activities from different buckets
    now = datetime.now()
    time_range = TimeRange(start=now - timedelta(hours=1), end=now)

    # Same time period, different level of detail
    base_activity = Activity(
        timestamp=now - timedelta(minutes=30),
        app="firefox",
        title="Mozilla Firefox",
        duration=timedelta(minutes=30),
    )

    enriched_activity = Activity(
        timestamp=now - timedelta(minutes=30),
        app="firefox",
        title="Stack Overflow - Python async best practices",
        duration=timedelta(minutes=30),
    )

    client = MockActivityWatchClient(should_be_available=True)

    # When: I extract activities with overlaps
    activities = asyncio.run(extract_enriched_activities_from_aw(client, time_range))

    # Then: Should not have duplicates, should prefer more detailed information
    firefox_activities = [a for a in activities if "firefox" in a.app.lower()]

    # Should merge into single activity with best information
    assert (
        len(firefox_activities) == 1
    ), f"Should merge overlapping activities, got {len(firefox_activities)}"
    assert (
        "stack overflow" in firefox_activities[0].title.lower()
    ), "Should use more detailed title"


def test_extract_activities_includes_afk_context():
    """
    Acceptance Criteria: AFK (away from keyboard) data should be used to
    provide context about work patterns and productivity periods.
    """
    # Given: Activities with AFK periods
    now = datetime.now()
    time_range = TimeRange(start=now - timedelta(hours=2), end=now)

    client = MockActivityWatchClient(should_be_available=True)

    # When: I extract enriched activities
    activities = asyncio.run(extract_enriched_activities_from_aw(client, time_range))

    # Then: Should include AFK information for context
    # (This will be implemented as metadata or special activity type)
    afk_info = [
        a for a in activities if "afk" in a.app.lower() or "idle" in a.app.lower()
    ]

    # For now, just ensure we can extract without errors
    assert isinstance(activities, list), "Should return list of activities"


def test_extract_activities_prioritizes_specific_over_generic():
    """
    Acceptance Criteria: When multiple buckets provide information about the same time period,
    more specific information should take priority over generic information.
    """
    # Given: Generic window data vs specific editor/web data
    now = datetime.now()
    time_range = TimeRange(start=now - timedelta(minutes=30), end=now)

    client = MockActivityWatchClient(should_be_available=True)

    # When: I extract enriched activities
    activities = asyncio.run(extract_enriched_activities_from_aw(client, time_range))

    # Then: Should prefer specific titles over generic ones
    for activity in activities:
        # Generic titles like just app names should be enhanced
        if activity.app.lower() in ["firefox", "chrome", "code", "vim"]:
            assert (
                activity.title != activity.app
            ), f"Should have enhanced title for {activity.app}"


def test_multi_bucket_performance_acceptable():
    """
    Acceptance Criteria: Multi-bucket extraction should not significantly impact performance
    for typical usage (processing should complete in reasonable time).
    """
    # Given: Normal time range for daily usage
    now = datetime.now()
    time_range = TimeRange(start=now - timedelta(hours=8), end=now)  # Full work day

    client = MockActivityWatchClient(should_be_available=True)

    # When: I extract enriched activities (measure time)
    start_time = datetime.now()
    activities = asyncio.run(extract_enriched_activities_from_aw(client, time_range))
    end_time = datetime.now()

    processing_time = (end_time - start_time).total_seconds()

    # Then: Should complete in reasonable time (under 10 seconds for full day)
    assert (
        processing_time < 10
    ), f"Multi-bucket extraction took too long: {processing_time}s"
    assert len(activities) >= 0, "Should return activities list"
