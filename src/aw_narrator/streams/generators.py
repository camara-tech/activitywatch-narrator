"""Narrative generation functions and LLM providers."""

import asyncio
from datetime import timedelta
from typing import Protocol

from aw_narrator.domain.models import Activity, Narrative
from aw_narrator.streams.processors import calculate_app_durations


class LLMProvider(Protocol):
    """Protocol for LLM providers."""

    async def generate(self, prompt: str) -> str:
        """Generate text from a prompt."""
        ...


def format_duration(duration: timedelta) -> str:
    """Format a timedelta into human-readable text.

    Args:
        duration: The timedelta to format

    Returns:
        Human-readable duration string
    """
    total_seconds = int(duration.total_seconds())

    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60

    parts = []

    if hours > 0:
        if hours == 1:
            parts.append("1 hour")
        else:
            parts.append(f"{hours} hours")

    if minutes > 0:
        if minutes == 1:
            parts.append("1 minute")
        else:
            parts.append(f"{minutes} minutes")

    if seconds > 0 and hours == 0:  # Only show seconds if less than an hour
        if seconds == 1:
            parts.append("1 second")
        else:
            parts.append(f"{seconds} seconds")

    if not parts:
        return "0 seconds"

    return " ".join(parts)


def create_activity_summary(activities: list[Activity]) -> str:
    """Create a structured summary of activities.

    Args:
        activities: List of Activity objects

    Returns:
        Formatted summary string
    """
    if not activities:
        return "No activities recorded."

    # Calculate time spent per app
    app_durations = calculate_app_durations(activities)

    # Create summary
    activity_count = len(activities)
    lines = [f"Activity Summary ({activity_count} activities):", ""]

    # Sort apps by duration (most time first)
    sorted_apps = sorted(app_durations.items(), key=lambda x: x[1], reverse=True)

    for app, duration in sorted_apps:
        formatted_duration = format_duration(duration)
        lines.append(f"• {app}: {formatted_duration}")

        # Add some activity details for this app
        app_activities = [a for a in activities if a.app == app]
        for activity in app_activities[:2]:  # Show first 2 activities
            lines.append(f"  - {activity.title}")

    lines.append("")
    total_duration = sum(app_durations.values(), timedelta())
    lines.append(f"Total active time: {format_duration(total_duration)}")

    return "\n".join(lines)


class SimpleLLMProvider:
    """Simple LLM provider for demonstration when no real LLM is available."""

    async def generate(self, prompt: str) -> str:
        """Generate a simple narrative response."""
        # Simulate some processing time
        await asyncio.sleep(0.1)

        return """# Activity Narrative

I engaged in various productive activities. The work involved multiple applications and different types of tasks, showing a balanced approach to getting things done.

## Summary
The activities show a pattern of focused work with good time management across different tools and applications."""


async def generate_narrative_from_activities(
    activities: list[Activity], llm_provider: LLMProvider, time_context: str = "daily"
) -> Narrative:
    """Generate a complete narrative from activities using an LLM.

    Args:
        activities: List of Activity objects
        llm_provider: LLM provider to use for generation
        time_context: Context description (e.g., "daily", "30-minute period from 2:00-2:30 PM")

    Returns:
        Generated Narrative object
    """
    # Create activity summary for the prompt
    summary = create_activity_summary(activities)

    # Create context-aware prompt for LLM
    prompt = f"""Please create a narrative summary of my {time_context} activities based on this data:

<ACTIVITY_SUMMARY>
{summary}
</ACTIVITY_SUMMARY>

<DEFINITIONS>
Windsurf: AI Coding IDE based on Visual Studio Code
ActivityWatch: Activity tracking tool
</DEFINITIONS>

Please write a coherent, human-readable summary in markdown format that describes how I spent my time during this {time_context}. Focus on the main activities and provide insights about productivity and time allocation. Keep it concise and to the point."""

    # Generate narrative text
    narrative_text = await llm_provider.generate(prompt)

    # Extract metadata from activities
    apps = set(activity.app for activity in activities)
    metadata = frozenset(apps)

    return Narrative(text=narrative_text, metadata=metadata)
