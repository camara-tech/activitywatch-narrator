"""Test helpers for dependency injection and mocking."""

from datetime import datetime, timedelta

from aw_narrator.adapters.activitywatch import ActivityWatchClient
from aw_narrator.domain.models import Activity, TimeRange


class MockActivityWatchClient(ActivityWatchClient):
    """Mock ActivityWatch client for testing."""

    def __init__(
        self,
        should_be_available: bool = True,
        mock_activities: list[Activity] = None,
        mock_buckets: dict = None,
    ):
        """Initialize mock client.

        Args:
            should_be_available: Whether the server should appear available
            mock_activities: Activities to return instead of real data
            mock_buckets: Dict mapping bucket types to activities
        """
        super().__init__()
        self._should_be_available = should_be_available
        self._mock_activities = mock_activities or self._create_default_activities()
        self._mock_buckets = mock_buckets or {"window": self._mock_activities}

    async def is_server_available(self) -> bool:
        """Return mock availability status."""
        return self._should_be_available

    async def get_events(
        self, bucket_id: str, time_range: TimeRange, limit: int = 1000
    ) -> list:
        """Return mock events data."""
        if not self._should_be_available:
            return []

        # Extract bucket type from bucket_id
        bucket_type = "window"  # default
        for btype in self._mock_buckets.keys():
            if btype in bucket_id:
                bucket_type = btype
                break

        # Get activities for this bucket type
        bucket_activities = self._mock_buckets.get(bucket_type, [])

        # Convert activities to mock events format
        events = []
        for activity in bucket_activities:
            # Only include activities within the time range
            if time_range.start <= activity.timestamp <= time_range.end:
                events.append(
                    {
                        "timestamp": activity.timestamp.isoformat() + "Z",
                        "duration": activity.duration.total_seconds(),
                        "data": {"app": activity.app, "title": activity.title},
                    }
                )
        return events

    async def list_buckets(self) -> list:
        """Return mock bucket list."""
        if not self._should_be_available:
            return []

        # Return buckets based on what we have in mock_buckets
        buckets = []
        for bucket_type, activities in self._mock_buckets.items():
            bucket_id = f"aw-watcher-{bucket_type}_test-machine"
            buckets.append({"id": bucket_id, "name": bucket_id, "type": bucket_type})
        return buckets

    async def find_bucket_by_type(self, bucket_type: str) -> str:
        """Find bucket ID by type."""
        if not self._should_be_available:
            return None

        if bucket_type in self._mock_buckets:
            return f"aw-watcher-{bucket_type}_test-machine"
        return None

    def get_bucket_activities(self, bucket_type: str) -> list[Activity]:
        """Get activities for a specific bucket type."""
        return self._mock_buckets.get(bucket_type, [])

    def _create_default_activities(self) -> list[Activity]:
        """Create default mock activities for testing."""
        now = datetime.now()
        return [
            Activity(
                timestamp=now.replace(hour=9, minute=0, second=0),
                app="vscode",
                title="main.py - activitywatch-narrator",
                duration=timedelta(hours=2),
            ),
            Activity(
                timestamp=now.replace(hour=11, minute=0, second=0),
                app="terminal",
                title="pytest tests/",
                duration=timedelta(minutes=30),
            ),
            Activity(
                timestamp=now.replace(hour=11, minute=30, second=0),
                app="firefox",
                title="Python asyncio documentation",
                duration=timedelta(minutes=45),
            ),
            Activity(
                timestamp=now.replace(hour=12, minute=15, second=0),
                app="vscode",
                title="README.md - project documentation",
                duration=timedelta(minutes=30),
            ),
        ]


def create_mock_activities_for_date(base_date: datetime) -> list[Activity]:
    """Create mock activities for a specific date."""
    return [
        Activity(
            timestamp=base_date.replace(hour=9, minute=0, second=0),
            app="vscode",
            title="main.py - test project",
            duration=timedelta(hours=1, minutes=30),
        ),
        Activity(
            timestamp=base_date.replace(hour=10, minute=30, second=0),
            app="terminal",
            title="git commit -m 'test'",
            duration=timedelta(minutes=15),
        ),
        Activity(
            timestamp=base_date.replace(hour=14, minute=0, second=0),
            app="firefox",
            title="Stack Overflow - Python testing",
            duration=timedelta(minutes=20),
        ),
    ]
