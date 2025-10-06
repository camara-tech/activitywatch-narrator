"""Pure functions for processing activities."""

from collections import defaultdict
from datetime import datetime, timedelta

from aw_narrator.domain.models import Activity, TimeRange


def group_activities_by_app(activities: list[Activity]) -> dict[str, list[Activity]]:
    """Group activities by application name.

    Args:
        activities: List of Activity objects

    Returns:
        Dictionary mapping app names to lists of activities
    """
    grouped: dict[str, list[Activity]] = defaultdict(list)
    for activity in activities:
        grouped[activity.app].append(activity)
    return dict(grouped)


def calculate_app_durations(activities: list[Activity]) -> dict[str, timedelta]:
    """Calculate total time spent in each application.

    Args:
        activities: List of Activity objects

    Returns:
        Dictionary mapping app names to total duration
    """
    durations: dict[str, timedelta] = defaultdict(timedelta)
    for activity in activities:
        durations[activity.app] += activity.duration
    return dict(durations)


def filter_activities_by_duration(
    activities: list[Activity], min_duration: timedelta
) -> list[Activity]:
    """Filter out activities shorter than the minimum duration.

    Args:
        activities: List of Activity objects
        min_duration: Minimum duration to include

    Returns:
        Filtered list of activities
    """
    return [activity for activity in activities if activity.duration >= min_duration]


def create_today_time_range(reference_date: datetime) -> TimeRange:
    """Create a time range covering the entire day of the reference date.

    Args:
        reference_date: A datetime on the day of interest

    Returns:
        TimeRange covering the entire day
    """
    start_of_day = reference_date.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = reference_date.replace(
        hour=23, minute=59, second=59, microsecond=999999
    )
    return TimeRange(start=start_of_day, end=end_of_day)
