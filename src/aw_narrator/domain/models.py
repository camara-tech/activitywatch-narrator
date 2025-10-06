"""Domain models for ActivityWatch Narrator."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Activity:
    """Represents a single activity from ActivityWatch data."""

    timestamp: datetime
    app: str
    title: str
    duration: timedelta

    def with_duration(self, new_duration: timedelta) -> "Activity":
        """Create a copy of this activity with a new duration."""
        return replace(self, duration=new_duration)


@dataclass(frozen=True)
class TimeRange:
    """Represents a time range with start and end times."""

    start: datetime
    end: datetime

    @property
    def duration(self) -> timedelta:
        """Calculate the duration of this time range."""
        return self.end - self.start


@dataclass(frozen=True)
class Narrative:
    """Represents a generated narrative with text and metadata."""

    text: str
    metadata: frozenset[str]

    def to_markdown(self) -> str:
        """Return the narrative text as markdown."""
        return self.text
