"""Stream processors for segmented narrative generation."""

import asyncio
from pathlib import Path

from aw_narrator.domain.checkpoints import (
    CheckpointManager,
    SegmentCheckpoint,
    SegmentStatus,
)
from aw_narrator.domain.models import Activity, Narrative, TimeRange
from aw_narrator.domain.segmentation import (
    ActivitySegment,
    ActivitySegmenter,
    SegmentConfig,
)
from aw_narrator.streams.generators import LLMProvider


async def generate_segmented_narrative(
    activities: list[Activity],
    time_range: TimeRange,
    llm_provider: LLMProvider,
    config: SegmentConfig | None = None,
    custom_segment_hours: float | None = None,
    custom_overlap_minutes: float | None = None,
    enable_checkpoints: bool = True,
    checkpoint_dir: Path | None = None,
) -> tuple[Narrative, str | None]:
    """Generate narrative from activities using segmentation when needed.

    Args:
        activities: List of activities to process
        time_range: Overall time range for the narrative
        llm_provider: LLM provider for narrative generation
        config: Optional segmentation configuration (deprecated in favor of custom parameters)
        custom_segment_hours: Custom segment duration in hours
        custom_overlap_minutes: Custom overlap between segments in minutes
        enable_checkpoints: Whether to save checkpoints for resume capability
        checkpoint_dir: Custom checkpoint directory (defaults to ~/.aw-narrator-checkpoints)

    Returns:
        Tuple of (Narrative, run_id or None if checkpoints disabled)
    """

    # Create config from custom parameters if provided
    if custom_segment_hours or custom_overlap_minutes:
        # Convert custom parameters to SegmentConfig format
        overlap_hours = (custom_overlap_minutes or 2) / 60.0  # Convert minutes to hours
        segment_hours = custom_segment_hours or 24

        # Debug removed for cleaner output

        # For custom segments, use custom overlap; for default segments, ensure minimum 1 hour
        if custom_segment_hours:
            # Custom segmentation: use exact overlap even if small
            overlap_hours_final = int(overlap_hours) if overlap_hours >= 1 else 0
        else:
            # Default segmentation: ensure at least 1 hour overlap
            overlap_hours_final = max(1, int(overlap_hours))

        config = SegmentConfig(
            max_activities_per_segment=200,  # Keep reasonable default
            overlap_hours=overlap_hours_final,
            min_segment_hours=6,  # Keep default minimum
            custom_segment_hours=segment_hours,  # Use custom segment duration
        )

    segmenter = ActivitySegmenter(config)
    segments = segmenter.create_segments(activities, time_range)

    # Print segmentation summary
    summary = segmenter.get_segment_summary(segments)
    print(summary)

    # Initialize checkpoint manager if enabled
    checkpoint_manager = CheckpointManager(checkpoint_dir) if enable_checkpoints else None
    run_id = None

    if len(segments) == 1:
        # No segmentation needed, use standard generation
        from aw_narrator.streams.generators import generate_narrative_from_activities

        narrative = await generate_narrative_from_activities(activities, llm_provider)
        return narrative, None

    # Create checkpoint run if enabled
    if checkpoint_manager:
        run_id = checkpoint_manager.generate_run_id(time_range, len(activities))
        checkpoint_manager.create_run(run_id, time_range, len(activities), len(segments))
        print(f"Checkpoint run ID: {run_id}")
        print(f"Checkpoints saved to: {checkpoint_manager.get_run_dir(run_id)}")

    # Process multiple segments
    segment_narratives = []
    failed_segments = []

    for segment in segments:
        print(
            f"Processing segment {segment.segment_number}/{segment.total_segments} "
            f"({segment.activity_count} activities, "
            f"{segment.duration_hours:.1f}h)"
        )

        # Generate narrative for this segment with time context
        from aw_narrator.streams.generators import generate_narrative_from_activities

        # Create time context description for this segment
        start_time = segment.time_range.start.strftime("%I:%M %p").lstrip("0")
        end_time = segment.time_range.end.strftime("%I:%M %p").lstrip("0")
        duration_hours = segment.duration_hours

        if duration_hours < 1:
            duration_minutes = int(duration_hours * 60)
            time_context = (
                f"{duration_minutes}-minute period from {start_time} to {end_time}"
            )
        else:
            time_context = (
                f"{duration_hours:.1f}-hour period from {start_time} to {end_time}"
            )

        # Try to generate narrative with timeout handling
        try:
            segment_narrative = await generate_narrative_from_activities(
                segment.activities, llm_provider, time_context=time_context
            )

            segment_narratives.append({"segment": segment, "narrative": segment_narrative})

            # Save successful checkpoint
            if checkpoint_manager:
                checkpoint_manager.save_segment_checkpoint(
                    run_id, segment, SegmentStatus.SUCCESS, segment_narrative
                )

            print(f"Segment {segment.segment_number} processed ✓")

        except asyncio.TimeoutError as e:
            error_msg = f"Timeout after waiting for LLM response"
            print(f"Segment {segment.segment_number} TIMEOUT ✗ - {error_msg}")
            failed_segments.append(segment.segment_number)

            # Save timeout checkpoint
            if checkpoint_manager:
                checkpoint_manager.save_segment_checkpoint(
                    run_id, segment, SegmentStatus.TIMEOUT, error_message=error_msg
                )

            # Create placeholder narrative
            placeholder = Narrative(
                text=f"[TIMEOUT: Segment {segment.segment_number} timed out during generation]",
                metadata=frozenset(),
            )
            segment_narratives.append({"segment": segment, "narrative": placeholder})

        except Exception as e:
            error_msg = f"Error: {str(e)}"
            print(f"Segment {segment.segment_number} ERROR ✗ - {error_msg}")
            failed_segments.append(segment.segment_number)

            # Save error checkpoint
            if checkpoint_manager:
                checkpoint_manager.save_segment_checkpoint(
                    run_id, segment, SegmentStatus.ERROR, error_message=error_msg
                )

            # Create placeholder narrative
            placeholder = Narrative(
                text=f"[ERROR: Segment {segment.segment_number} failed - {error_msg}]",
                metadata=frozenset(),
            )
            segment_narratives.append({"segment": segment, "narrative": placeholder})

    # Report failed segments
    if failed_segments:
        print(f"\n⚠️  {len(failed_segments)} segment(s) failed: {failed_segments}")
        if checkpoint_manager:
            print(f"To retry failed segments, run: aw-narrator --resume {run_id}")

    # Combine segments into final narrative
    print("Combining segments into cohesive narrative...")
    combined_narrative = await _combine_segment_narratives(
        segment_narratives, time_range, llm_provider
    )

    print("Segmented narrative generation complete ✓")
    return combined_narrative, run_id


async def _combine_segment_narratives(
    segment_narratives: list[dict],
    overall_time_range: TimeRange,
    llm_provider: LLMProvider,
) -> Narrative:
    """Combine multiple segment narratives into a cohesive whole with preserved segment structure."""

    # Extract text from all segments with better temporal context
    segment_texts = []
    all_metadata = set()

    for item in segment_narratives:
        segment = item["segment"]
        narrative = item["narrative"]

        # Create better segment header with temporal context
        segment_header = _create_segment_header(segment, overall_time_range)

        # Preserve the actual narrative content from each segment
        segment_content = f"{segment_header}\n\n{narrative.text}\n"
        segment_texts.append(segment_content)
        all_metadata.update(narrative.metadata)

    # Create a combined narrative with preserved segment structure
    combined_content = f"""# Multi-Day Activity Summary

Generated from {len(segment_narratives)} time segments for comprehensive analysis.

{chr(10).join(segment_texts)}

## Overall Summary

This multi-period analysis covers {len(segment_narratives)} distinct time segments, providing both detailed segment-specific insights and overall patterns across the entire time range.
"""

    return Narrative(text=combined_content, metadata=frozenset(all_metadata))


def _create_segment_header(segment: ActivitySegment, overall_range: TimeRange) -> str:
    """Create a descriptive header for a segment with temporal context."""

    # Calculate what part of the overall range this segment covers
    segment_start = segment.time_range.start
    segment_end = segment.time_range.end

    # If this looks like daily segmentation, use day-based headers
    if segment.duration_hours >= 20:  # Roughly a full day
        day_offset = (segment_start.date() - overall_range.start.date()).days
        if day_offset == 0:
            day_name = "Today"
        elif day_offset == 1:
            day_name = "Yesterday"
        else:
            day_name = f"Day {day_offset + 1}"

        return f"## {day_name}: {segment.activity_count} Activities ({segment.duration_hours:.1f}h)"

    # For shorter segments, use time-based headers
    else:
        start_time = segment_start.strftime("%H:%M")
        end_time = segment_end.strftime("%H:%M")
        date_str = segment_start.strftime("%Y-%m-%d")

        return f"## {date_str} {start_time}-{end_time}: {segment.activity_count} Activities"


async def resume_from_checkpoints(
    run_id: str,
    llm_provider: LLMProvider,
    checkpoint_dir: Path | None = None,
) -> tuple[Narrative, list[int]]:
    """Resume narrative generation from checkpoints, regenerating only failed segments.

    Args:
        run_id: The checkpoint run ID to resume
        llm_provider: LLM provider for narrative generation
        checkpoint_dir: Custom checkpoint directory

    Returns:
        Tuple of (combined_narrative, list of segment numbers that were regenerated)

    Raises:
        ValueError: If run_id doesn't exist or has no checkpoints
    """
    from datetime import datetime

    checkpoint_manager = CheckpointManager(checkpoint_dir)

    # Load metadata
    metadata = checkpoint_manager.load_metadata(run_id)
    if not metadata:
        raise ValueError(f"No checkpoint run found with ID: {run_id}")

    print(f"Resuming checkpoint run: {run_id}")
    print(f"Original run created: {metadata.created_at}")
    print(f"Time range: {metadata.time_range_start} to {metadata.time_range_end}")
    print(f"Total segments: {metadata.total_segments}")

    # Load all checkpoints
    all_checkpoints = checkpoint_manager.get_all_checkpoints(run_id)
    if not all_checkpoints:
        raise ValueError(f"No checkpoints found for run: {run_id}")

    # Identify failed segments
    failed_checkpoints = [
        cp for cp in all_checkpoints
        if cp.status in (SegmentStatus.TIMEOUT, SegmentStatus.ERROR)
    ]

    if not failed_checkpoints:
        print("No failed segments found. All segments completed successfully.")
        # Just combine existing narratives
        segment_narratives = []
        for cp in all_checkpoints:
            if cp.narrative_text:
                narrative = Narrative(text=cp.narrative_text, metadata=frozenset())
                # Reconstruct segment info for header
                segment = ActivitySegment(
                    activities=[],  # Not needed for combining
                    time_range=TimeRange(
                        start=datetime.fromisoformat(cp.time_range_start),
                        end=datetime.fromisoformat(cp.time_range_end),
                    ),
                    segment_number=cp.segment_number,
                    total_segments=cp.total_segments,
                )
                segment_narratives.append({"segment": segment, "narrative": narrative})

        overall_range = TimeRange(
            start=datetime.fromisoformat(metadata.time_range_start),
            end=datetime.fromisoformat(metadata.time_range_end),
        )
        combined = await _combine_segment_narratives(segment_narratives, overall_range, llm_provider)
        return combined, []

    print(f"\nFound {len(failed_checkpoints)} failed segment(s) to regenerate:")
    for cp in failed_checkpoints:
        status_icon = "⏱️" if cp.status == SegmentStatus.TIMEOUT else "❌"
        print(f"  {status_icon} Segment {cp.segment_number}: {cp.status.value} - {cp.error_message}")

    # Regenerate failed segments
    regenerated_segments = []
    segment_narratives = []

    for cp in all_checkpoints:
        if cp.status == SegmentStatus.SUCCESS:
            # Use existing successful narrative
            narrative = Narrative(text=cp.narrative_text, metadata=frozenset())
            segment = ActivitySegment(
                activities=[],
                time_range=TimeRange(
                    start=datetime.fromisoformat(cp.time_range_start),
                    end=datetime.fromisoformat(cp.time_range_end),
                ),
                segment_number=cp.segment_number,
                total_segments=cp.total_segments,
            )
            segment_narratives.append({"segment": segment, "narrative": narrative})
            print(f"Segment {cp.segment_number} - using cached result ✓")

        else:
            # Regenerate failed segment
            print(f"Regenerating segment {cp.segment_number}/{cp.total_segments}...")

            # Load activities for this segment
            run_dir = checkpoint_manager.get_run_dir(run_id)
            activities_file = run_dir / f"segment_{cp.segment_number:03d}_activities.json"

            if not activities_file.exists():
                print(f"  ERROR: Activities file not found for segment {cp.segment_number}")
                continue

            # Reconstruct activities from saved data
            import json
            from datetime import timedelta

            activities_data = json.loads(activities_file.read_text())
            activities = [
                Activity(
                    timestamp=datetime.fromisoformat(a["timestamp"]),
                    app=a["app"],
                    title=a["title"],
                    duration=timedelta(seconds=a["duration"]),
                )
                for a in activities_data
            ]

            # Create segment
            segment = ActivitySegment(
                activities=activities,
                time_range=TimeRange(
                    start=datetime.fromisoformat(cp.time_range_start),
                    end=datetime.fromisoformat(cp.time_range_end),
                ),
                segment_number=cp.segment_number,
                total_segments=cp.total_segments,
            )

            # Generate narrative with time context
            from aw_narrator.streams.generators import generate_narrative_from_activities

            start_time = segment.time_range.start.strftime("%I:%M %p").lstrip("0")
            end_time = segment.time_range.end.strftime("%I:%M %p").lstrip("0")
            duration_hours = segment.duration_hours

            if duration_hours < 1:
                duration_minutes = int(duration_hours * 60)
                time_context = f"{duration_minutes}-minute period from {start_time} to {end_time}"
            else:
                time_context = f"{duration_hours:.1f}-hour period from {start_time} to {end_time}"

            try:
                narrative = await generate_narrative_from_activities(
                    activities, llm_provider, time_context=time_context
                )

                # Save updated checkpoint
                checkpoint_manager.save_segment_checkpoint(
                    run_id, segment, SegmentStatus.SUCCESS, narrative
                )

                segment_narratives.append({"segment": segment, "narrative": narrative})
                regenerated_segments.append(cp.segment_number)
                print(f"  Segment {cp.segment_number} regenerated successfully ✓")

            except asyncio.TimeoutError:
                error_msg = "Timeout after waiting for LLM response"
                print(f"  Segment {cp.segment_number} TIMEOUT again ✗")
                checkpoint_manager.save_segment_checkpoint(
                    run_id, segment, SegmentStatus.TIMEOUT, error_message=error_msg
                )
                placeholder = Narrative(
                    text=f"[TIMEOUT: Segment {cp.segment_number} timed out during generation]",
                    metadata=frozenset(),
                )
                segment_narratives.append({"segment": segment, "narrative": placeholder})

            except Exception as e:
                error_msg = f"Error: {str(e)}"
                print(f"  Segment {cp.segment_number} ERROR ✗ - {error_msg}")
                checkpoint_manager.save_segment_checkpoint(
                    run_id, segment, SegmentStatus.ERROR, error_message=error_msg
                )
                placeholder = Narrative(
                    text=f"[ERROR: Segment {cp.segment_number} failed - {error_msg}]",
                    metadata=frozenset(),
                )
                segment_narratives.append({"segment": segment, "narrative": placeholder})

    # Combine all segments
    print("\nCombining segments into cohesive narrative...")
    overall_range = TimeRange(
        start=datetime.fromisoformat(metadata.time_range_start),
        end=datetime.fromisoformat(metadata.time_range_end),
    )
    combined_narrative = await _combine_segment_narratives(
        segment_narratives, overall_range, llm_provider
    )

    print(f"Resume complete! Regenerated {len(regenerated_segments)} segment(s).")
    return combined_narrative, regenerated_segments
