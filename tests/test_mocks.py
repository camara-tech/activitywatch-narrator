"""Mock implementations for testing."""

import asyncio
import re


class MockLLMProvider:
    """Mock LLM provider for testing."""

    async def generate(self, prompt: str) -> str:
        """Generate a mock narrative response.

        Args:
            prompt: The prompt to respond to

        Returns:
            Mock narrative text
        """
        # Simulate some processing time
        await asyncio.sleep(0.1)

        # Detect time context and activity level from prompt
        time_context = "daily"
        activity_level = "normal"

        # Extract activity count if mentioned in prompt summary
        activity_match = re.search(r"(\d+)\s+activities?", prompt.lower())
        if activity_match:
            activity_count = int(activity_match.group(1))
            if activity_count > 300:
                activity_level = "very_busy"
            elif activity_count > 100:
                activity_level = "busy"
            elif activity_count < 30:
                activity_level = "light"

        if "minute period" in prompt.lower():
            time_context = "short focused session"
        elif "hour" in prompt.lower() and "activities" in prompt.lower():
            if "2-hour" in prompt.lower() or "3-hour" in prompt.lower():
                time_context = "extended work session"
            elif "1-hour" in prompt.lower():
                time_context = "focused hour"

        # Generate a mock response based on common patterns and time context
        if "coding" in prompt.lower() or "vscode" in prompt.lower():
            if time_context == "short focused session":
                return """# Focused Development Session

During this period, I maintained concentrated focus on development work using VS Code.

## Key Activities
- **Active Coding**: Implemented specific functionality with continuous progress
- **Problem Solving**: Worked through technical challenges systematically

This was an intensive, focused development period showing deep engagement with the codebase."""
            else:
                return """# Development Work Session

This was a productive coding session focused on development work using various tools.

## Key Activities
- **Code Development**: Worked extensively in VS Code on coding projects
- **Testing & Debugging**: Resolved issues and implemented new functionality
- **Research**: Studied documentation and best practices

This session demonstrated focused development work with good technical progress."""

        # Default response based on time context and activity level
        if time_context == "short focused session":
            if activity_level == "light":
                return """# Quiet Activity Period

During this time period, I had a few light activities with minimal engagement.

## Summary
This was a brief and quiet period with light activity levels across applications."""
            else:
                return """# Focused Activity Period

During this time period, I engaged in concentrated work activities showing sustained focus.

## Summary
This was a brief but productive period with consistent engagement across applications."""
        elif activity_level == "very_busy":
            return """# Very Active Work Period

Today was an exceptionally busy and active day with numerous activities across many applications, demonstrating intensive multitasking and extensive engagement.

## Summary
The activities show a very busy period with extensive work across multiple tools and applications."""
        elif activity_level == "busy":
            return """# Active Work Session

Today involved many productive activities across different applications, showing an active and engaged work pattern.

## Summary
The activities demonstrate a busy period with active engagement across various tools and applications."""
        elif activity_level == "light":
            return """# Light Activity Period

Today had minimal activities with few applications used, indicating a quiet work period.

## Summary
The activities show a light period with minimal engagement across applications."""
        else:
            return """# Activity Narrative

Today I engaged in various productive activities across different applications, showing a balanced approach to task management.

## Summary
The activities demonstrate focused work with good time management and consistent productivity."""


class NoOpLLMProvider:
    """No-op LLM provider for fast testing without narrative generation."""

    async def generate(self, prompt: str) -> str:
        """Return a minimal response immediately."""
        return "# Test Narrative\n\nTest content for fast execution."
