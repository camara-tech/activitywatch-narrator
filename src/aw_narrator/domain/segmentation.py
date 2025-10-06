"""Domain models and logic for activity segmentation."""

from dataclasses import dataclass
from datetime import timedelta

from aw_narrator.domain.models import Activity, TimeRange


@dataclass(frozen=True)
class SegmentConfig:
    """Configuration for activity segmentation."""

    max_activities_per_segment: int = 200  # Reasonable size for LLM processing
    overlap_hours: int = 2  # Hours of overlap between segments for continuity
    min_segment_hours: int = 6  # Minimum hours per segment
    custom_segment_hours: float | None = (
        None  # Custom segment duration in hours (overrides defaults)
    )


@dataclass(frozen=True)
class ActivitySegment:
    """A segment of activities with metadata."""

    activities: list[Activity]
    time_range: TimeRange
    segment_number: int
    total_segments: int
    has_overlap_with_previous: bool = False

    @property
    def activity_count(self) -> int:
        """Get the number of activities in this segment."""
        return len(self.activities)

    @property
    def duration_hours(self) -> float:
        """Get the duration of this segment in hours."""
        duration = self.time_range.end - self.time_range.start
        return duration.total_seconds() / 3600


class ActivitySegmenter:
    """Handles segmentation of large activity datasets."""

    def __init__(self, config: SegmentConfig | None = None):
        """Initialize segmenter with configuration."""
        self.config = config or SegmentConfig()

    def should_segment(self, activities: list[Activity], time_range: TimeRange) -> bool:
        """Determine if the activities should be segmented."""
        # Always segment if custom segment duration is specified
        if self.config.custom_segment_hours:
            # Debug removed for cleaner output
            return True

        # Segment if we have too many activities or a very long time range
        if len(activities) > self.config.max_activities_per_segment:
            return True

        # Segment if time range is longer than 3 days
        duration = time_range.end - time_range.start
        if duration.total_seconds() > 3 * 24 * 3600:  # 3 days
            return True

        return False

    def create_segments(
        self, activities: list[Activity], time_range: TimeRange
    ) -> list[ActivitySegment]:
        """Create segments from activities with proper overlap."""
        if not self.should_segment(activities, time_range):
            # Return single segment if no segmentation needed
            return [
                ActivitySegment(
                    activities=activities,
                    time_range=time_range,
                    segment_number=1,
                    total_segments=1,
                    has_overlap_with_previous=False,
                )
            ]

        # Sort activities by timestamp to ensure proper ordering
        sorted_activities = sorted(activities, key=lambda a: a.timestamp)

        # Calculate segment boundaries based on time and activity count
        segments = []

        # Use custom segment duration if provided, otherwise default to 1 day
        if self.config.custom_segment_hours:
            segment_duration = timedelta(hours=self.config.custom_segment_hours)
        else:
            segment_duration = timedelta(days=1)  # 1 day per segment base

        overlap_duration = timedelta(hours=self.config.overlap_hours)

        current_start = time_range.start
        segment_number = 1

        while current_start < time_range.end:
            # Calculate segment end time
            segment_end = min(current_start + segment_duration, time_range.end)

            # Extend segment if we have very few activities
            segment_activities = [
                a
                for a in sorted_activities
                if current_start <= a.timestamp <= segment_end
            ]

            # If segment is too small, extend it (but only for automatic segmentation, not custom)
            if not self.config.custom_segment_hours:
                while (
                    len(segment_activities) < 50
                    and segment_end < time_range.end
                    and (segment_end - current_start).total_seconds() < 2 * 24 * 3600
                ):  # Max 2 days
                    segment_end += timedelta(hours=6)
                    segment_activities = [
                        a
                        for a in sorted_activities
                        if current_start <= a.timestamp <= segment_end
                    ]

            # Create segment time range
            segment_time_range = TimeRange(start=current_start, end=segment_end)

            # Create the segment
            if segment_activities:  # Only create segment if it has activities
                segment = ActivitySegment(
                    activities=segment_activities,
                    time_range=segment_time_range,
                    segment_number=segment_number,
                    total_segments=0,  # Will be set later
                    has_overlap_with_previous=segment_number > 1,
                )
                segments.append(segment)
                segment_number += 1

            # Move to next segment with overlap
            current_start = segment_end - overlap_duration

            # Prevent infinite loops
            if segment_end >= time_range.end:
                break

        # Update total segments count for all segments
        total_segments = len(segments)
        segments = [
            ActivitySegment(
                activities=seg.activities,
                time_range=seg.time_range,
                segment_number=seg.segment_number,
                total_segments=total_segments,
                has_overlap_with_previous=seg.has_overlap_with_previous,
            )
            for seg in segments
        ]

        return segments

    def get_segment_summary(self, segments: list[ActivitySegment]) -> str:
        """Get a summary of segmentation for user feedback."""
        if not segments:
            return "No activities to process"

        if len(segments) == 1:
            return f"Processing {segments[0].activity_count} activities in single narrative"

        total_activities = sum(seg.activity_count for seg in segments)
        avg_activities = total_activities // len(segments)

        return (
            f"Segmented into {len(segments)} parts "
            f"(~{avg_activities} activities each) for optimal processing"
        )
