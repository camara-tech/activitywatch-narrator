"""Integration tests for checkpoint system."""

import asyncio
import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from aw_narrator.domain.checkpoints import (
    CheckpointManager,
    CheckpointMetadata,
    SegmentCheckpoint,
    SegmentStatus,
)
from aw_narrator.domain.models import Activity, Narrative, TimeRange
from aw_narrator.domain.segmentation import ActivitySegment


class TestCheckpointManager:
    """Test checkpoint manager functionality."""

    def test_generate_run_id(self):
        """Test run ID generation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CheckpointManager(Path(tmpdir))

            time_range = TimeRange(
                start=datetime(2024, 1, 1, 0, 0),
                end=datetime(2024, 1, 1, 23, 59),
            )

            run_id = manager.generate_run_id(time_range, 100)

            assert run_id is not None
            assert len(run_id) > 0
            assert "_" in run_id  # Should contain timestamp and hash

    def test_create_and_load_run(self):
        """Test creating and loading a checkpoint run."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CheckpointManager(Path(tmpdir))

            time_range = TimeRange(
                start=datetime(2024, 1, 1, 0, 0),
                end=datetime(2024, 1, 1, 23, 59),
            )

            run_id = manager.generate_run_id(time_range, 100)
            metadata = manager.create_run(run_id, time_range, 100, 5)

            assert metadata.run_id == run_id
            assert metadata.total_activities == 100
            assert metadata.total_segments == 5

            # Load metadata
            loaded_metadata = manager.load_metadata(run_id)
            assert loaded_metadata is not None
            assert loaded_metadata.run_id == run_id
            assert loaded_metadata.total_activities == 100

    def test_save_and_load_segment_checkpoint(self):
        """Test saving and loading segment checkpoints."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CheckpointManager(Path(tmpdir))

            time_range = TimeRange(
                start=datetime(2024, 1, 1, 0, 0),
                end=datetime(2024, 1, 1, 23, 59),
            )

            run_id = manager.generate_run_id(time_range, 100)
            manager.create_run(run_id, time_range, 100, 3)

            # Create a segment
            activities = [
                Activity(
                    timestamp=datetime(2024, 1, 1, 10, 0),
                    app="TestApp",
                    title="Test Activity",
                    duration=timedelta(minutes=30),
                )
            ]

            segment = ActivitySegment(
                activities=activities,
                time_range=TimeRange(
                    start=datetime(2024, 1, 1, 10, 0),
                    end=datetime(2024, 1, 1, 11, 0),
                ),
                segment_number=1,
                total_segments=3,
            )

            narrative = Narrative(text="Test narrative", metadata=frozenset(["TestApp"]))

            # Save checkpoint
            manager.save_segment_checkpoint(
                run_id, segment, SegmentStatus.SUCCESS, narrative
            )

            # Load checkpoint
            loaded_checkpoint = manager.load_segment_checkpoint(run_id, 1)
            assert loaded_checkpoint is not None
            assert loaded_checkpoint.segment_number == 1
            assert loaded_checkpoint.status == SegmentStatus.SUCCESS
            assert loaded_checkpoint.narrative_text == "Test narrative"

    def test_get_failed_segments(self):
        """Test retrieving failed segments."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CheckpointManager(Path(tmpdir))

            time_range = TimeRange(
                start=datetime(2024, 1, 1, 0, 0),
                end=datetime(2024, 1, 1, 23, 59),
            )

            run_id = manager.generate_run_id(time_range, 100)
            manager.create_run(run_id, time_range, 100, 3)

            # Create segments with different statuses
            for i in range(1, 4):
                activities = [
                    Activity(
                        timestamp=datetime(2024, 1, 1, 10 + i, 0),
                        app="TestApp",
                        title="Test Activity",
                        duration=timedelta(minutes=30),
                    )
                ]

                segment = ActivitySegment(
                    activities=activities,
                    time_range=TimeRange(
                        start=datetime(2024, 1, 1, 10 + i, 0),
                        end=datetime(2024, 1, 1, 11 + i, 0),
                    ),
                    segment_number=i,
                    total_segments=3,
                )

                if i == 1:
                    # Success
                    narrative = Narrative(text="Success", metadata=frozenset())
                    manager.save_segment_checkpoint(
                        run_id, segment, SegmentStatus.SUCCESS, narrative
                    )
                elif i == 2:
                    # Timeout
                    manager.save_segment_checkpoint(
                        run_id,
                        segment,
                        SegmentStatus.TIMEOUT,
                        error_message="Timeout error",
                    )
                else:
                    # Error
                    manager.save_segment_checkpoint(
                        run_id,
                        segment,
                        SegmentStatus.ERROR,
                        error_message="Some error",
                    )

            # Get failed segments
            failed = manager.get_failed_segments(run_id)
            assert len(failed) == 2
            assert failed[0].segment_number == 2
            assert failed[0].status == SegmentStatus.TIMEOUT
            assert failed[1].segment_number == 3
            assert failed[1].status == SegmentStatus.ERROR

    def test_list_runs(self):
        """Test listing checkpoint runs."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CheckpointManager(Path(tmpdir))

            # Create multiple runs
            time_range = TimeRange(
                start=datetime(2024, 1, 1, 0, 0),
                end=datetime(2024, 1, 1, 23, 59),
            )

            run_id1 = manager.generate_run_id(time_range, 100)
            run_id2 = manager.generate_run_id(time_range, 200)

            manager.create_run(run_id1, time_range, 100, 3)
            manager.create_run(run_id2, time_range, 200, 5)

            # List runs
            runs = manager.list_runs()
            assert len(runs) == 2
            assert run_id1 in runs
            assert run_id2 in runs

    def test_cleanup_run(self):
        """Test cleaning up a checkpoint run."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CheckpointManager(Path(tmpdir))

            time_range = TimeRange(
                start=datetime(2024, 1, 1, 0, 0),
                end=datetime(2024, 1, 1, 23, 59),
            )

            run_id = manager.generate_run_id(time_range, 100)
            manager.create_run(run_id, time_range, 100, 3)

            # Verify run exists
            assert manager.load_metadata(run_id) is not None

            # Cleanup
            manager.cleanup_run(run_id)

            # Verify run is gone
            assert manager.load_metadata(run_id) is None
            assert run_id not in manager.list_runs()


class MockTimeoutLLMProvider:
    """Mock LLM provider that times out on specific segments."""

    def __init__(self, timeout_segments: list[int]):
        """Initialize with list of segment numbers that should timeout."""
        self.timeout_segments = timeout_segments
        self.call_count = 0

    async def generate(self, prompt: str) -> str:
        """Generate response, timing out for specific segments."""
        self.call_count += 1

        # Determine segment number from prompt
        if f"segment {self.call_count}" in prompt.lower() or self.call_count in self.timeout_segments:
            raise asyncio.TimeoutError("Simulated timeout")

        return f"Generated narrative for segment {self.call_count}"


@pytest.mark.asyncio
async def test_segmented_narrative_with_timeout_and_checkpoints():
    """Test that timeouts are properly saved to checkpoints."""
    from aw_narrator.streams.segmented_narrative import generate_segmented_narrative

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create activities spanning multiple segments
        activities = []
        for hour in range(3):
            for minute in range(0, 60, 10):
                activities.append(
                    Activity(
                        timestamp=datetime(2024, 1, 1, hour, minute),
                        app=f"App{hour}",
                        title=f"Activity at {hour}:{minute:02d}",
                        duration=timedelta(minutes=10),
                    )
                )

        time_range = TimeRange(
            start=datetime(2024, 1, 1, 0, 0),
            end=datetime(2024, 1, 1, 3, 0),
        )

        # Use mock provider that times out on segment 2
        llm_provider = MockTimeoutLLMProvider(timeout_segments=[2])

        # Generate with checkpoints enabled
        narrative, run_id = await generate_segmented_narrative(
            activities,
            time_range,
            llm_provider,
            custom_segment_hours=1.0,
            enable_checkpoints=True,
            checkpoint_dir=Path(tmpdir),
        )

        # Verify checkpoint was created
        assert run_id is not None

        # Load checkpoints
        manager = CheckpointManager(Path(tmpdir))
        checkpoints = manager.get_all_checkpoints(run_id)

        # Should have 3 segments
        assert len(checkpoints) == 3

        # Segment 2 should have timed out
        failed = manager.get_failed_segments(run_id)
        assert len(failed) == 1
        assert failed[0].segment_number == 2
        assert failed[0].status == SegmentStatus.TIMEOUT

        # Narrative should contain timeout placeholder
        assert "[TIMEOUT:" in narrative.text
