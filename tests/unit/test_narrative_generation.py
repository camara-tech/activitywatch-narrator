"""Unit tests for narrative generation."""

import asyncio
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from aw_narrator.domain.models import Activity, Narrative
from aw_narrator.streams.generators import (
    create_activity_summary,
    format_duration,
    generate_narrative_from_activities,
)
from tests.test_mocks import MockLLMProvider


def test_format_duration():
    """
    Acceptance Criteria: Durations should be formatted in human-readable way.
    """
    # Given: Various durations
    test_cases = [
        (timedelta(minutes=30), "30 minutes"),
        (timedelta(hours=1, minutes=15), "1 hour 15 minutes"),
        (timedelta(hours=2), "2 hours"),
        (timedelta(seconds=45), "45 seconds"),
        (timedelta(hours=1), "1 hour"),
        (timedelta(minutes=1), "1 minute"),
    ]

    for duration, expected in test_cases:
        # When: I format the duration
        result = format_duration(duration)

        # Then: It should be human readable
        assert result == expected, f"Expected '{expected}' but got '{result}'"


def test_create_activity_summary():
    """
    Acceptance Criteria: Should create a structured summary of activities.
    """
    # Given: A list of activities
    activities = [
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 0, 0),
            app="vscode",
            title="main.py - activitywatch-narrator",
            duration=timedelta(minutes=45),
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 45, 0),
            app="firefox",
            title="GitHub - activitywatch/aw-narrator",
            duration=timedelta(minutes=30),
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 10, 15, 0),
            app="vscode",
            title="test_narrative.py",
            duration=timedelta(minutes=20),
        ),
    ]

    # When: I create an activity summary
    summary = create_activity_summary(activities)

    # Then: It should contain structured information
    assert "vscode" in summary
    assert "firefox" in summary
    assert "1 hour 5 minutes" in summary  # Total vscode time: 45 + 20
    assert "30 minutes" in summary  # Firefox time
    assert "main.py" in summary
    assert "GitHub" in summary


def test_mock_llm_provider():
    """
    Acceptance Criteria: Mock LLM should generate coherent narrative.
    """
    # Given: A mock LLM provider
    llm = MockLLMProvider()

    # When: I ask it to generate a narrative
    prompt = "Generate a narrative about coding activities"
    result = asyncio.run(llm.generate(prompt))

    # Then: It should return a coherent response
    assert isinstance(result, str)
    assert len(result) > 50  # Should be substantial
    result_lower = result.lower()
    assert (
        "today" in result_lower
        or "activities" in result_lower
        or "worked" in result_lower
    )


def test_generate_narrative_from_activities():
    """
    Acceptance Criteria: Should generate a complete narrative from activities.
    """
    # Given: A list of activities
    activities = [
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 0, 0),
            app="vscode",
            title="main.py - activitywatch-narrator",
            duration=timedelta(minutes=60),
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 10, 0, 0),
            app="firefox",
            title="Documentation research",
            duration=timedelta(minutes=30),
        ),
    ]

    # And: A mock LLM provider
    llm = MockLLMProvider()

    # When: I generate a narrative
    narrative = asyncio.run(generate_narrative_from_activities(activities, llm))

    # Then: It should be a complete Narrative object
    assert isinstance(narrative, Narrative)
    assert len(narrative.text) > 100  # Should be substantial
    assert narrative.metadata  # Should have metadata

    # And: It should be formatted as markdown
    markdown = narrative.to_markdown()
    assert isinstance(markdown, str)
    assert len(markdown) > 0


def test_narrative_coherence():
    """
    Acceptance Criteria: Narrative should be coherent and human-readable.
    """
    # Given: Activities representing a typical work session
    activities = [
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 0, 0),
            app="vscode",
            title="main.py",
            duration=timedelta(hours=2),
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 11, 0, 0),
            app="terminal",
            title="pytest tests/",
            duration=timedelta(minutes=30),
        ),
        Activity(
            timestamp=datetime(2024, 9, 19, 11, 30, 0),
            app="firefox",
            title="Python documentation",
            duration=timedelta(minutes=45),
        ),
    ]

    # When: I generate a narrative
    llm = MockLLMProvider()
    narrative = asyncio.run(generate_narrative_from_activities(activities, llm))

    # Then: The narrative should be coherent
    text = narrative.text.lower()

    # Should mention the main activities
    assert "coding" in text or "programming" in text or "development" in text
    assert "testing" in text or "pytest" in text
    assert "research" in text or "documentation" in text

    # Should have time references (either specific times or general time words)
    assert (
        "2 hours" in text
        or "hour" in text
        or "am" in text
        or "pm" in text
        or "morning" in text
        or "time" in text
    )
    assert "30 minutes" in text or "minutes" in text or "session" in text

    # Should be structured
    assert len(narrative.text.split("\n")) > 3  # Multiple lines/paragraphs
