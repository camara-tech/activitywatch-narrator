"""Test dependency injection patterns."""

import asyncio
from datetime import datetime, timedelta

from aw_narrator.adapters.llm_factory import LLMConfig, LLMProviderFactory
from aw_narrator.domain.models import Activity
from aw_narrator.streams.generators import (
    generate_narrative_from_activities,
)
from tests.test_mocks import MockLLMProvider, NoOpLLMProvider


class CustomTestLLMProvider:
    """Custom LLM provider for specific test scenarios."""

    def __init__(self, response: str):
        self.response = response

    async def generate(self, prompt: str) -> str:
        """Return predefined response."""
        return self.response


def test_factory_pattern():
    """Test LLM provider factory for dependency injection."""
    # Given: Factory with registered providers
    factory = LLMProviderFactory()

    # When: I create different provider types
    simple_provider = factory.create("simple")
    lmstudio_provider = factory.create("lmstudio", base_url="http://test:1234")

    # Then: Should create correct provider types
    assert simple_provider.__class__.__name__ == "SimpleLLMProvider"
    assert lmstudio_provider.__class__.__name__ == "LMStudioProvider"
    assert hasattr(lmstudio_provider, "base_url")


def test_configuration_based_injection():
    """Test configuration-based dependency injection."""
    # Given: LLM configuration
    config = LLMConfig(default_provider="simple", lmstudio_url="http://custom:5678")

    # When: I create providers through configuration
    default_provider = config.create_provider()
    lmstudio_provider = config.create_provider("lmstudio")

    # Then: Should respect configuration
    assert default_provider.__class__.__name__ == "SimpleLLMProvider"
    assert lmstudio_provider.__class__.__name__ == "LMStudioProvider"


def test_custom_provider_registration():
    """Test registering custom providers at runtime."""

    # Given: A custom provider class
    class TestProvider:
        async def generate(self, prompt: str) -> str:
            return "# Test Response\n\nCustom test provider response"

    # When: I register it with the factory
    LLMProviderFactory.register_provider("test", TestProvider)

    # Then: I can create instances of it
    provider = LLMProviderFactory.create("test")
    assert provider.__class__.__name__ == "TestProvider"

    # And it's listed in available providers
    available = LLMProviderFactory.get_available_providers()
    assert "test" in available


def test_test_specific_provider_injection():
    """Test injecting test-specific providers into narrative generation."""
    # Given: Activities and a custom test provider
    activities = [
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 0, 0),
            app="test-app",
            title="Test Activity",
            duration=timedelta(minutes=30),
        )
    ]

    custom_response = "# Custom Test Narrative\n\nThis is a test-specific response."
    test_provider = CustomTestLLMProvider(custom_response)

    # When: I generate narrative with injected provider
    narrative = asyncio.run(
        generate_narrative_from_activities(activities, test_provider)
    )

    # Then: Should use the injected provider's response
    assert narrative.text == custom_response
    assert "test-app" in narrative.metadata


def test_fast_test_with_noop_provider():
    """Test using NoOp provider for fast test execution."""
    # Given: Activities and NoOp provider for speed
    activities = [
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 0, 0),
            app="vscode",
            title="main.py",
            duration=timedelta(minutes=45),
        )
    ]

    noop_provider = NoOpLLMProvider()

    # When: I generate narrative (should be very fast)
    import time

    start_time = time.time()
    narrative = asyncio.run(
        generate_narrative_from_activities(activities, noop_provider)
    )
    end_time = time.time()

    # Then: Should complete quickly and return minimal content
    execution_time = end_time - start_time
    assert execution_time < 0.1  # Should be nearly instant
    assert "Test Narrative" in narrative.text
    assert len(narrative.text) < 100  # Minimal content


def test_mock_provider_with_activity_awareness():
    """Test MockLLMProvider activity-level awareness."""
    # Given: Different activity levels (avoid coding keywords to test activity-level logic)
    light_activities = [
        Activity(
            timestamp=datetime(2024, 9, 19, 9, 0, 0),
            app="browser",
            title="Reading documentation",
            duration=timedelta(minutes=10),
        )
    ] * 15  # 15 activities = light

    busy_activities = [
        Activity(
            timestamp=datetime(2024, 9, 19, 10, 0, 0),
            app="slack",
            title="Team meeting",
            duration=timedelta(minutes=5),
        )
    ] * 150  # 150 activities = busy

    mock_provider = MockLLMProvider()

    # When: I generate narratives for different activity levels
    light_narrative = asyncio.run(
        generate_narrative_from_activities(light_activities, mock_provider)
    )
    busy_narrative = asyncio.run(
        generate_narrative_from_activities(busy_activities, mock_provider)
    )

    # Then: Should generate different content based on activity level
    assert (
        "Light Activity" in light_narrative.text
        or "minimal" in light_narrative.text.lower()
    )
    assert "Active" in busy_narrative.text or "busy" in busy_narrative.text.lower()
    assert light_narrative.text != busy_narrative.text
