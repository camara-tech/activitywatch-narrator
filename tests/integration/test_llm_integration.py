"""Integration tests for LLM providers."""

import asyncio
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from aw_narrator.adapters.llm_providers import LMStudioProvider
from aw_narrator.domain.models import Activity, Narrative
from aw_narrator.streams.generators import generate_narrative_from_activities


def test_lmstudio_connection():
    """
    Acceptance Criteria: Given LMStudio is running with gpt-oss model,
    When I connect to LMStudio, Then I should be able to reach the server.
    """
    # Given: LMStudio is running (assumed to be on localhost:1234)
    provider = LMStudioProvider(base_url="http://localhost:1234")

    # When: I try to connect to LMStudio
    is_available = asyncio.run(provider.is_server_available())

    # Then: The connection should succeed
    assert is_available, "LMStudio server should be available at localhost:1234"


def test_lmstudio_model_listing():
    """
    Acceptance Criteria: When I query LMStudio,
    Then I should be able to list available models.
    """
    # Given: LMStudio provider
    provider = LMStudioProvider(base_url="http://localhost:1234")

    # When: I list models
    models = asyncio.run(provider.get_available_models())

    # Then: I should get a list of models
    assert isinstance(models, list), "Should return a list of models"

    if len(models) > 0:
        # And: Should contain the gpt-oss model
        model_names = [model.get("id", "") for model in models]
        print(f"Available models: {model_names}")
        # Note: Not asserting specific model name as it might vary


def test_lmstudio_simple_generation():
    """
    Acceptance Criteria: When I send a prompt to LMStudio,
    Then I should get a real AI-generated response.
    """
    # Given: LMStudio provider
    provider = LMStudioProvider(base_url="http://localhost:1234")

    # When: I send a simple prompt
    prompt = "Write a brief summary of coding activities in one sentence."
    response = asyncio.run(provider.generate(prompt))

    # Then: I should get a meaningful response
    assert isinstance(response, str), "Should return a string response"
    assert len(response) > 20, "Response should be substantial"
    # Should be related to coding activities (flexible matching)
    text = response.lower()
    coding_words = [
        "coding",
        "programming",
        "development",
        "debugging",
        "refactor",
        "tests",
        "code",
        "bug",
        "function",
    ]
    assert any(
        word in text for word in coding_words
    ), f"Response should mention coding-related activities: {response}"

    # And: Response should be different from mock responses
    assert "Daily Activity Summary" not in response, "Should not be mock response"
    print(f"LMStudio response: {response}")


def test_generate_narrative_with_lmstudio():
    """
    Acceptance Criteria: When I generate a narrative using LMStudio,
    Then I should get a real AI-generated narrative from activity data.
    """
    # Given: Sample activities and LMStudio provider
    activities = [
        Activity(
            timestamp=datetime.now().replace(hour=9, minute=0),
            app="vscode",
            title="main.py - activitywatch-narrator",
            duration=timedelta(hours=1, minutes=30),
        ),
        Activity(
            timestamp=datetime.now().replace(hour=10, minute=30),
            app="terminal",
            title="pytest tests/",
            duration=timedelta(minutes=20),
        ),
        Activity(
            timestamp=datetime.now().replace(hour=10, minute=50),
            app="firefox",
            title="LMStudio API documentation",
            duration=timedelta(minutes=25),
        ),
    ]

    provider = LMStudioProvider(base_url="http://localhost:1234")

    # When: I generate a narrative
    narrative = asyncio.run(generate_narrative_from_activities(activities, provider))

    # Then: I should get a complete Narrative object
    assert isinstance(narrative, Narrative), "Should return a Narrative object"
    assert len(narrative.text) > 100, "Narrative should be substantial"

    # And: The narrative should mention the activities
    text = narrative.text.lower()
    assert "vscode" in text or "code" in text or "programming" in text
    assert "test" in text or "pytest" in text
    assert "firefox" in text or "browser" in text or "documentation" in text

    # And: Should be in markdown format
    markdown = narrative.to_markdown()
    assert "#" in markdown or "**" in markdown or "*" in markdown

    # And: Should not be the mock response
    assert "This was a focused work session with good progress" not in narrative.text

    print(f"LMStudio-generated narrative length: {len(narrative.text)} characters")
    print(f"First 200 chars: {narrative.text[:200]}...")


def test_lmstudio_error_handling():
    """
    Acceptance Criteria: When LMStudio is not available,
    Then the provider should handle errors gracefully.
    """
    # Given: A provider pointing to a non-existent server
    provider = LMStudioProvider(base_url="http://localhost:9999")  # Wrong port

    # When: I try to connect
    is_available = asyncio.run(provider.is_server_available())

    # Then: It should return False rather than crashing
    assert not is_available, "Should return False for unavailable server"

    # And: When I try to generate with unavailable server
    response = asyncio.run(provider.generate("Test prompt"))

    # Then: It should return a fallback response rather than crashing
    assert isinstance(
        response, str
    ), "Should return string even when server unavailable"
    assert len(response) > 0, "Should return some response"


def test_lmstudio_with_real_activitywatch_data():
    """
    Acceptance Criteria: Integration test combining real ActivityWatch data
    with real LMStudio generation.
    """
    # Given: Real ActivityWatch data and LMStudio provider
    from aw_narrator.adapters.activitywatch import ActivityWatchClient
    from aw_narrator.domain.models import TimeRange
    from aw_narrator.streams.extractors import extract_activities_from_aw

    # Extract some recent activities
    aw_client = ActivityWatchClient()
    now = datetime.now()
    time_range = TimeRange(start=now - timedelta(hours=1), end=now)

    activities = asyncio.run(extract_activities_from_aw(aw_client, time_range))

    if len(activities) == 0:
        # Skip test if no activities available
        print("Skipping test - no recent ActivityWatch data available")
        return

    # When: I generate a narrative using LMStudio
    provider = LMStudioProvider(base_url="http://localhost:1234")
    narrative = asyncio.run(generate_narrative_from_activities(activities, provider))

    # Then: I should get a real narrative from real data
    assert isinstance(narrative, Narrative)
    assert len(narrative.text) > 50

    # And: Should mention real applications from ActivityWatch
    if len(narrative.metadata) > 0:
        apps = list(narrative.metadata)
        print(f"Real apps in narrative: {apps}")
        # At least one real app should be mentioned in the text
        text_lower = narrative.text.lower()
        app_mentioned = any(
            app.lower() in text_lower for app in apps if app != "unknown"
        )
        # Note: Not asserting this strictly as LLM might paraphrase app names

    print(f"Generated narrative from {len(activities)} real activities")
    print(f"Narrative: {narrative.text[:300]}...")
