"""Activity extraction functions."""

from collections import defaultdict
from datetime import UTC, datetime, timedelta

from aw_narrator.adapters.activitywatch import ActivityWatchClient
from aw_narrator.domain.models import Activity, TimeRange


async def extract_activities_from_aw(
    client: ActivityWatchClient, time_range: TimeRange, bucket_type: str = "window"
) -> list[Activity]:
    """Extract activities from ActivityWatch within a time range.

    Args:
        client: ActivityWatch client
        time_range: Time range to extract activities from
        bucket_type: Type of bucket to extract from

    Returns:
        List of Activity objects
    """
    # Find the appropriate bucket
    bucket_id = await client.find_bucket_by_type(bucket_type)
    if not bucket_id:
        return []

    # Get events from the bucket
    events = await client.get_events(bucket_id, time_range, limit=1000)

    # Convert events to Activity objects
    activities = []
    for event in events:
        try:
            activity = _convert_event_to_activity(event)
            if activity:
                activities.append(activity)
        except Exception:
            # Skip malformed events
            continue

    return activities


def _convert_event_to_activity(event: dict) -> Activity | None:
    """Convert an ActivityWatch event to an Activity object.

    Args:
        event: Raw event dictionary from ActivityWatch

    Returns:
        Activity object or None if conversion fails
    """
    try:
        # Parse timestamp
        timestamp_str = event.get("timestamp")
        if not timestamp_str:
            return None

        # Handle both formats: with and without timezone
        if timestamp_str.endswith("Z"):
            # UTC timestamp - convert to local time
            timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
            # Convert UTC to local time
            timestamp = timestamp.replace(tzinfo=UTC).astimezone().replace(tzinfo=None)
        elif "+" in timestamp_str or "-" in timestamp_str.split("T")[-1]:
            # Timestamp with timezone info
            timestamp = datetime.fromisoformat(timestamp_str)
            # Convert to local time
            if timestamp.tzinfo is not None:
                timestamp = timestamp.astimezone().replace(tzinfo=None)
        else:
            # No timezone info - assume local time
            timestamp = datetime.fromisoformat(timestamp_str)

        # Parse duration
        duration_seconds = event.get("duration", 0)
        duration = timedelta(seconds=duration_seconds)

        # Extract app and title from data
        data = event.get("data", {})
        app = data.get("app", "unknown")
        title = data.get("title", "")

        # Clean up the data
        if not title:
            title = app

        return Activity(timestamp=timestamp, app=app, title=title, duration=duration)

    except Exception:
        return None


async def extract_enriched_activities_from_aw(
    client: ActivityWatchClient, time_range: TimeRange
) -> list[Activity]:
    """Extract activities from all available ActivityWatch buckets and merge overlapping information.

    Args:
        client: ActivityWatch client
        time_range: Time range to extract activities from

    Returns:
        List of enriched Activity objects with merged information from multiple buckets
    """
    # Get all available buckets
    buckets = await client.get_buckets()
    if not buckets:
        return []

    # Categorize buckets by type and priority
    bucket_priority = {
        "web": 1,  # Highest priority - most specific
        "editor": 2,  # High priority - specific to development
        "window": 3,  # Medium priority - general application info
        "afk": 4,  # Lower priority - context information
    }

    # Group buckets by type
    buckets_by_type = defaultdict(list)
    for bucket in buckets:
        bucket_id = bucket.get("id", "")
        bucket_type = _extract_bucket_type(bucket_id)
        if bucket_type:
            buckets_by_type[bucket_type].append(bucket_id)

    # Extract activities from each bucket type
    all_activities = []
    for bucket_type in bucket_priority:
        if bucket_type in buckets_by_type:
            for bucket_id in buckets_by_type[bucket_type]:
                events = await client.get_events(bucket_id, time_range, limit=1000)
                bucket_activities = []
                for event in events:
                    try:
                        activity = _convert_event_to_activity(event)
                        if activity:
                            # Create tuple with activity and bucket type for merging logic
                            bucket_activities.append((activity, bucket_type))
                    except Exception:
                        continue
                all_activities.extend(bucket_activities)

    # Merge overlapping activities with intelligent prioritization
    merged_activities = _merge_overlapping_activities(all_activities, bucket_priority)

    # Sort by timestamp
    merged_activities.sort(key=lambda a: a.timestamp)

    return merged_activities


def _extract_bucket_type(bucket_id: str) -> str | None:
    """Extract the bucket type from bucket ID.

    Args:
        bucket_id: ActivityWatch bucket ID (e.g., 'aw-watcher-web-chrome_hostname')

    Returns:
        Bucket type string or None
    """
    if not bucket_id:
        return None

    # Common ActivityWatch bucket patterns
    if "web" in bucket_id or "browser" in bucket_id:
        return "web"
    elif "editor" in bucket_id or "vscode" in bucket_id or "vim" in bucket_id:
        return "editor"
    elif "window" in bucket_id or "currentwindow" in bucket_id:
        return "window"
    elif "afk" in bucket_id:
        return "afk"

    return "window"  # Default fallback


def _merge_overlapping_activities(
    activity_tuples: list[tuple], bucket_priority: dict[str, int]
) -> list[Activity]:
    """Merge activities that overlap in time, preferring higher priority sources.

    Args:
        activity_tuples: List of (activity, bucket_type) tuples from different buckets
        bucket_priority: Dict mapping bucket types to priority (lower number = higher priority)

    Returns:
        List of merged activities
    """
    if not activity_tuples:
        return []

    # Group activities by time periods (with tolerance for slight misalignment)
    time_groups = defaultdict(list)

    for activity, bucket_type in activity_tuples:
        # Create time key with 30-second resolution for grouping
        time_key = int(activity.timestamp.timestamp() // 30) * 30
        time_groups[time_key].append((activity, bucket_type))

    merged = []

    for time_key, group_tuples in time_groups.items():
        if len(group_tuples) == 1:
            # No overlap, use as-is
            activity, _ = group_tuples[0]
            merged.append(activity)
        else:
            # Multiple activities in same time period - merge them
            merged_activity = _merge_activity_group(group_tuples, bucket_priority)
            if merged_activity:
                merged.append(merged_activity)

    return merged


def _merge_activity_group(
    group_tuples: list[tuple], bucket_priority: dict[str, int]
) -> Activity | None:
    """Merge a group of overlapping activities into a single activity.

    Args:
        group_tuples: List of (activity, bucket_type) tuples that overlap in time
        bucket_priority: Priority mapping for bucket types

    Returns:
        Merged activity or None
    """
    if not group_tuples:
        return None

    if len(group_tuples) == 1:
        activity, _ = group_tuples[0]
        return activity

    # Sort by bucket priority (lower number = higher priority)
    sorted_tuples = sorted(group_tuples, key=lambda t: bucket_priority.get(t[1], 999))

    # Use highest priority activity as base
    base_activity, base_bucket_type = sorted_tuples[0]

    # Merge information from other activities
    best_title = base_activity.title
    best_app = base_activity.app
    total_duration = base_activity.duration

    # Look for more specific titles (longer, more descriptive)
    for activity, bucket_type in sorted_tuples:
        if len(activity.title) > len(best_title) and activity.title != activity.app:
            best_title = activity.title

        # Use more specific app names if available
        if (
            activity.app
            and activity.app != "unknown"
            and len(activity.app) > len(best_app)
        ):
            best_app = activity.app

        # Use longest duration
        total_duration = max(total_duration, activity.duration)

    # Create merged activity
    merged = Activity(
        timestamp=base_activity.timestamp,
        app=best_app,
        title=best_title,
        duration=total_duration,
    )

    return merged
