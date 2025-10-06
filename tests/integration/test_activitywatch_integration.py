"""Integration tests for ActivityWatch connection."""

import asyncio
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from aw_narrator.adapters.activitywatch import ActivityWatchClient
from aw_narrator.domain.models import Activity, TimeRange
from aw_narrator.streams.extractors import extract_activities_from_aw


def test_activitywatch_client_connection():
    """
    Acceptance Criteria: Given I have ActivityWatch running and collecting data,
    When I connect to ActivityWatch, Then I should be able to reach the server.
    """
    # Given: ActivityWatch is running (assumed to be on localhost:5600)
    client = ActivityWatchClient(base_url="http://localhost:5600")

    # When: I try to connect to ActivityWatch
    # Then: The connection should succeed (we'll test this with a simple ping)
    is_connected = asyncio.run(client.is_server_available())

    # Then: We should be able to connect
    assert is_connected, "ActivityWatch server should be available at localhost:5600"


def test_activitywatch_client_list_buckets():
    """
    Acceptance Criteria: When I query ActivityWatch,
    Then I should be able to list available data buckets.
    """
    # Given: ActivityWatch client
    client = ActivityWatchClient(base_url="http://localhost:5600")

    # When: I list buckets
    buckets = asyncio.run(client.get_buckets())

    # Then: I should get a list of buckets
    assert isinstance(buckets, list), "Should return a list of buckets"
    assert (
        len(buckets) > 0
    ), "Should have at least one bucket (assuming ActivityWatch has been running)"

    # And: Each bucket should have required fields
    for bucket in buckets:
        assert "id" in bucket, "Each bucket should have an id"
        assert "type" in bucket, "Each bucket should have a type"


def test_extract_real_activities_from_activitywatch():
    """
    Acceptance Criteria: Given I have ActivityWatch running and collecting data,
    When I extract activities for today, Then I should get real activity data.
    """
    # Given: ActivityWatch is running and we have a time range for today
    client = ActivityWatchClient(base_url="http://localhost:5600")

    # Create a time range for the last few hours (more likely to have data)
    now = datetime.now()
    start_time = now - timedelta(hours=6)  # Last 6 hours
    time_range = TimeRange(start=start_time, end=now)

    # When: I extract activities
    activities = asyncio.run(extract_activities_from_aw(client, time_range))

    # Then: I should get a list of Activity objects
    assert isinstance(activities, list), "Should return a list of activities"

    if len(activities) > 0:  # Only test if we have data
        activity = activities[0]

        # And: Each activity should be properly formatted
        assert isinstance(activity, Activity), "Should return Activity objects"
        assert isinstance(
            activity.timestamp, datetime
        ), "Should have datetime timestamp"
        assert isinstance(activity.app, str), "Should have string app name"
        assert isinstance(activity.title, str), "Should have string title"
        assert isinstance(
            activity.duration, timedelta
        ), "Should have timedelta duration"

        # And: Activity should have reasonable values
        assert len(activity.app) > 0, "App name should not be empty"
        assert activity.duration > timedelta(0), "Duration should be positive"
        assert activity.timestamp <= now, "Timestamp should not be in the future"


def test_extract_activities_with_window_bucket():
    """
    Acceptance Criteria: When I extract activities from the window watcher bucket,
    Then I should get window title information.
    """
    # Given: ActivityWatch client
    client = ActivityWatchClient(base_url="http://localhost:5600")

    # And: A recent time range
    now = datetime.now()
    time_range = TimeRange(start=now - timedelta(hours=2), end=now)  # Last 2 hours

    # When: I extract activities specifically from window bucket
    activities = asyncio.run(
        extract_activities_from_aw(client, time_range, bucket_type="window")
    )

    # Then: Activities should contain window information
    if len(activities) > 0:
        activity = activities[0]

        # Window activities should have app and title info
        assert activity.app is not None, "Window activity should have app info"
        assert activity.title is not None, "Window activity should have title info"

        # Common applications we might see
        common_apps = ["firefox", "chrome", "vscode", "code", "terminal", "bash", "zsh"]
        app_found = any(
            common_app in activity.app.lower() for common_app in common_apps
        )

        # Don't assert this strictly since we don't know what's running,
        # but print for debugging
        print(f"Found activity: {activity.app} - {activity.title}")


def test_activitywatch_error_handling():
    """
    Acceptance Criteria: When ActivityWatch is not available,
    Then the client should handle errors gracefully.
    """
    # Given: A client pointing to a non-existent server
    client = ActivityWatchClient(base_url="http://localhost:9999")  # Wrong port

    # When: I try to connect
    is_connected = asyncio.run(client.is_server_available())

    # Then: It should return False rather than crashing
    assert not is_connected, "Should return False for unavailable server"

    # And: When I try to get buckets from unavailable server
    buckets = asyncio.run(client.get_buckets())

    # Then: It should return empty list rather than crashing
    assert buckets == [], "Should return empty list when server unavailable"
