"""Unit tests for domain models."""

import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from aw_narrator.domain.models import Activity, Narrative, TimeRange


def test_activity_creation():
    """
    Acceptance Criteria: Activity model should represent a single activity
    with timestamp, app, title, and duration.
    """
    # Given: Activity data
    timestamp = datetime(2024, 9, 19, 9, 0, 0)
    app = "vscode"
    title = "main.py - activitywatch-narrator"
    duration = timedelta(minutes=30)

    # When: I create an Activity
    activity = Activity(timestamp=timestamp, app=app, title=title, duration=duration)

    # Then: It should have the correct properties
    assert activity.timestamp == timestamp
    assert activity.app == app
    assert activity.title == title
    assert activity.duration == duration


def test_activity_immutability():
    """
    Acceptance Criteria: Activity objects should be immutable
    but allow creating modified copies.
    """
    # Given: An activity
    activity = Activity(
        timestamp=datetime(2024, 9, 19, 9, 0, 0),
        app="vscode",
        title="main.py",
        duration=timedelta(minutes=30),
    )

    # When: I create a modified copy
    new_activity = activity.with_duration(timedelta(minutes=45))

    # Then: Original should be unchanged
    assert activity.duration == timedelta(minutes=30)
    # And: New activity should have updated duration
    assert new_activity.duration == timedelta(minutes=45)
    # And: Other properties should be the same
    assert new_activity.timestamp == activity.timestamp
    assert new_activity.app == activity.app
    assert new_activity.title == activity.title


def test_time_range_creation():
    """
    Acceptance Criteria: TimeRange should represent a period with start and end times.
    """
    # Given: Start and end times
    start = datetime(2024, 9, 19, 9, 0, 0)
    end = datetime(2024, 9, 19, 17, 0, 0)

    # When: I create a TimeRange
    time_range = TimeRange(start=start, end=end)

    # Then: It should have correct properties
    assert time_range.start == start
    assert time_range.end == end
    assert time_range.duration == timedelta(hours=8)


def test_narrative_creation():
    """
    Acceptance Criteria: Narrative should contain text and metadata about activities.
    """
    # Given: Narrative components
    text = "Today I spent 4 hours coding in VSCode, working on the ActivityWatch narrator project."
    metadata = frozenset(["vscode", "coding", "productivity"])

    # When: I create a Narrative
    narrative = Narrative(text=text, metadata=metadata)

    # Then: It should have correct properties
    assert narrative.text == text
    assert narrative.metadata == metadata


def test_narrative_markdown_formatting():
    """
    Acceptance Criteria: Narrative should be formatted as clean markdown.
    """
    # Given: A narrative with markdown content
    text = """# Daily Activity Summary

## Morning (9:00 AM - 12:00 PM)
- **VSCode**: Worked on main.py for 2 hours
- **Firefox**: Research and documentation for 1 hour

## Total Time
- **Coding**: 2 hours
- **Research**: 1 hour
"""
    narrative = Narrative(text=text, metadata=frozenset(["coding", "research"]))

    # When: I get the markdown output
    markdown = narrative.to_markdown()

    # Then: It should be properly formatted markdown
    assert markdown.startswith("# Daily Activity Summary")
    assert "## Morning" in markdown
    assert "**VSCode**" in markdown
    assert "**Coding**: 2 hours" in markdown
