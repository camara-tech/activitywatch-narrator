"""Unit tests for activity processing functions."""

import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from aw_narrator.domain.models import Activity
from aw_narrator.streams.processors import (
    calculate_app_durations,
    create_today_time_range,
    filter_activities_by_duration,
    group_activities_by_app,
)


def test_group_activities_by_app():
    """
    Acceptance Criteria: Activities should be grouped by application
    to calculate time spent per app.
    """
    # Given: A list of activities from different apps
    activities = [
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 0, 0),
            app="vscode",
            title="main.py",
            duration=timedelta(minutes=30),
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 30, 0),
            app="firefox",
            title="GitHub",
            duration=timedelta(minutes=15),
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 10, 0, 0),
            app="vscode",
            title="test.py",
            duration=timedelta(minutes=45),
        ),
    ]

    # When: I group activities by app
    grouped = group_activities_by_app(activities)

    # Then: Activities should be grouped correctly
    assert "vscode" in grouped
    assert "firefox" in grouped
    assert len(grouped["vscode"]) == 2
    assert len(grouped["firefox"]) == 1
    assert grouped["vscode"][0].title == "main.py"
    assert grouped["vscode"][1].title == "test.py"


def test_calculate_app_durations():
    """
    Acceptance Criteria: The narrative should include time spent on different applications.
    """
    # Given: Activities from different apps
    activities = [
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 0, 0),
            app="vscode",
            title="main.py",
            duration=timedelta(minutes=30),
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 30, 0),
            app="firefox",
            title="GitHub",
            duration=timedelta(minutes=15),
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 10, 0, 0),
            app="vscode",
            title="test.py",
            duration=timedelta(minutes=45),
        ),
    ]

    # When: I calculate app durations
    durations = calculate_app_durations(activities)

    # Then: Total time per app should be calculated correctly
    assert durations["vscode"] == timedelta(minutes=75)  # 30 + 45
    assert durations["firefox"] == timedelta(minutes=15)


def test_filter_activities_by_duration():
    """
    Acceptance Criteria: Activities shorter than minimum duration should be filtered out.
    """
    # Given: Activities of varying durations
    activities = [
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 0, 0),
            app="vscode",
            title="main.py",
            duration=timedelta(minutes=30),
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 30, 0),
            app="slack",
            title="Quick message",
            duration=timedelta(seconds=10),  # Very short activity
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 10, 0, 0),
            app="firefox",
            title="Research",
            duration=timedelta(minutes=20),
        ),
    ]

    # When: I filter activities by minimum duration
    min_duration = timedelta(minutes=1)
    filtered = filter_activities_by_duration(activities, min_duration)

    # Then: Short activities should be filtered out
    assert len(filtered) == 2
    app_names = [activity.app for activity in filtered]
    assert "vscode" in app_names
    assert "firefox" in app_names
    assert "slack" not in app_names


def test_create_today_time_range():
    """
    Acceptance Criteria: Should be able to create a time range for "today".
    """
    # Given: A specific date
    reference_date = datetime(2024, 9, 19, 14, 30, 0)  # 2:30 PM on Sept 19

    # When: I create today's time range
    time_range = create_today_time_range(reference_date)

    # Then: It should span the entire day
    assert time_range.start == datetime(2024, 9, 19, 0, 0, 0)
    assert time_range.end == datetime(2024, 9, 19, 23, 59, 59, 999999)
    # Duration should be almost exactly 24 hours (86399.999999 seconds)
    duration_seconds = time_range.duration.total_seconds()
    assert 86399.9 <= duration_seconds <= 86400.0


# We need pytest for the approx function, let's make it optional
def test_create_today_time_range_simple():
    """
    Acceptance Criteria: Should be able to create a time range for "today".
    Simple version without pytest.approx.
    """
    # Given: A specific date
    reference_date = datetime(2024, 9, 19, 14, 30, 0)  # 2:30 PM on Sept 19

    # When: I create today's time range
    time_range = create_today_time_range(reference_date)

    # Then: It should span the entire day
    assert time_range.start.date() == reference_date.date()
    assert time_range.start.hour == 0
    assert time_range.start.minute == 0
    assert time_range.start.second == 0
    assert time_range.end.date() == reference_date.date()
    assert time_range.end.hour == 23
    assert time_range.end.minute == 59
