"""ActivityWatch client adapter."""

import asyncio
import json
import os
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen

from aw_narrator.domain.models import TimeRange


class ActivityWatchClient:
    """Client for connecting to ActivityWatch server."""

    def __init__(self, base_url: str = "http://localhost:5600", timeout: float | None = None):
        """Initialize the ActivityWatch client.

        Args:
            base_url: Base URL for the ActivityWatch server
            timeout: Request timeout in seconds (default: 60)
        """
        self.base_url = base_url.rstrip("/")
        # Default to 60 seconds, or use environment variable, or use provided timeout
        default_timeout = float(os.getenv("AW_CLIENT_TIMEOUT", "60.0"))
        self.timeout = timeout if timeout is not None else default_timeout

    async def is_server_available(self) -> bool:
        """Check if the ActivityWatch server is available.

        Returns:
            True if server is reachable, False otherwise
        """

        def _check_server():
            try:
                with urlopen(
                    f"{self.base_url}/api/0/info", timeout=self.timeout
                ) as response:
                    return response.status == 200
            except Exception:
                return False

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _check_server)

    async def get_buckets(self) -> list[dict[str, Any]]:
        """Get list of available buckets from ActivityWatch.

        Returns:
            List of bucket information dictionaries
        """

        def _get_buckets():
            try:
                with urlopen(
                    f"{self.base_url}/api/0/buckets", timeout=self.timeout
                ) as response:
                    if response.status == 200:
                        buckets_dict = json.loads(response.read().decode())
                        # Convert dict of buckets to list
                        return [
                            {"id": bucket_id, **bucket_info}
                            for bucket_id, bucket_info in buckets_dict.items()
                        ]
                return []
            except Exception:
                return []

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _get_buckets)

    async def get_events(
        self, bucket_id: str, time_range: TimeRange, limit: int | None = None
    ) -> list[dict[str, Any]]:
        """Get events from a specific bucket within a time range.

        Args:
            bucket_id: ID of the bucket to query
            time_range: Time range to query
            limit: Maximum number of events to return

        Returns:
            List of event dictionaries
        """

        def _get_events():
            try:
                # Format datetime with timezone for ActivityWatch API
                # ActivityWatch expects ISO format with timezone
                import time

                tz_offset = time.strftime("%z")
                if not tz_offset:
                    tz_offset = "+00:00"  # Default to UTC if no timezone info
                else:
                    # Format timezone offset correctly (add colon)
                    tz_offset = tz_offset[:3] + ":" + tz_offset[3:]

                start_iso = time_range.start.strftime("%Y-%m-%dT%H:%M:%S") + tz_offset
                end_iso = time_range.end.strftime("%Y-%m-%dT%H:%M:%S") + tz_offset

                params = {
                    "start": start_iso,
                    "end": end_iso,
                }
                if limit:
                    params["limit"] = str(limit)

                url = f"{self.base_url}/api/0/buckets/{bucket_id}/events?{urlencode(params)}"

                with urlopen(url, timeout=self.timeout) as response:
                    if response.status == 200:
                        content = response.read().decode()
                        result = json.loads(content)
                        return result
                return []
            except Exception:
                # Silently handle errors - server might be unavailable
                return []

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _get_events)

    async def find_bucket_by_type(self, bucket_type: str) -> str | None:
        """Find the first bucket of a given type.

        Args:
            bucket_type: Type of bucket to find (e.g., "currentwindow", "afkstatus", "window")

        Returns:
            Bucket ID if found, None otherwise
        """
        buckets = await self.get_buckets()
        for bucket in buckets:
            bucket_id = bucket.get("id", "")
            # Match both exact type and with hostname suffix
            if bucket.get(
                "type"
            ) == f"aw-watcher-{bucket_type}" or bucket_id.startswith(
                f"aw-watcher-{bucket_type}_"
            ):
                return bucket["id"]
        return None
