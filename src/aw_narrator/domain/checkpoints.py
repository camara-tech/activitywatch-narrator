"""Domain models and logic for checkpoint management."""

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from aw_narrator.domain.models import Activity, Narrative, TimeRange
from aw_narrator.domain.segmentation import ActivitySegment


class SegmentStatus(Enum):
    """Status of a segment generation."""

    PENDING = "pending"
    SUCCESS = "success"
    TIMEOUT = "timeout"
    ERROR = "error"


@dataclass
class SegmentCheckpoint:
    """Checkpoint data for a single segment."""

    segment_number: int
    total_segments: int
    status: SegmentStatus
    time_range_start: str  # ISO format
    time_range_end: str  # ISO format
    activity_count: int
    narrative_text: str | None = None
    error_message: str | None = None
    timestamp: str | None = None  # When this checkpoint was created

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "segment_number": self.segment_number,
            "total_segments": self.total_segments,
            "status": self.status.value,
            "time_range_start": self.time_range_start,
            "time_range_end": self.time_range_end,
            "activity_count": self.activity_count,
            "narrative_text": self.narrative_text,
            "error_message": self.error_message,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SegmentCheckpoint":
        """Create from dictionary."""
        return cls(
            segment_number=data["segment_number"],
            total_segments=data["total_segments"],
            status=SegmentStatus(data["status"]),
            time_range_start=data["time_range_start"],
            time_range_end=data["time_range_end"],
            activity_count=data["activity_count"],
            narrative_text=data.get("narrative_text"),
            error_message=data.get("error_message"),
            timestamp=data.get("timestamp"),
        )


@dataclass
class CheckpointMetadata:
    """Metadata for a checkpoint run."""

    run_id: str
    created_at: str
    time_range_start: str
    time_range_end: str
    total_activities: int
    total_segments: int

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CheckpointMetadata":
        """Create from dictionary."""
        return cls(**data)


class CheckpointManager:
    """Manages checkpoint files for segment generation."""

    def __init__(self, checkpoint_dir: Path | None = None):
        """Initialize checkpoint manager.

        Args:
            checkpoint_dir: Base directory for checkpoints. Defaults to ~/.aw-narrator-checkpoints
        """
        if checkpoint_dir is None:
            checkpoint_dir = Path.home() / ".aw-narrator-checkpoints"
        self.checkpoint_dir = checkpoint_dir
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

    def generate_run_id(
        self, time_range: TimeRange, total_activities: int
    ) -> str:
        """Generate a unique run ID based on time range and activity count.

        Args:
            time_range: The time range for this run
            total_activities: Total number of activities

        Returns:
            Unique run ID string
        """
        # Create a hash from time range and activity count
        hash_input = f"{time_range.start.isoformat()}_{time_range.end.isoformat()}_{total_activities}"
        hash_digest = hashlib.md5(hash_input.encode()).hexdigest()[:12]
        # Add timestamp for uniqueness
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{timestamp}_{hash_digest}"

    def get_run_dir(self, run_id: str) -> Path:
        """Get the directory for a specific run.

        Args:
            run_id: The run ID

        Returns:
            Path to the run directory
        """
        return self.checkpoint_dir / run_id

    def create_run(
        self,
        run_id: str,
        time_range: TimeRange,
        total_activities: int,
        total_segments: int,
    ) -> CheckpointMetadata:
        """Create a new checkpoint run.

        Args:
            run_id: Unique run identifier
            time_range: Overall time range
            total_activities: Total number of activities
            total_segments: Total number of segments

        Returns:
            CheckpointMetadata object
        """
        run_dir = self.get_run_dir(run_id)
        run_dir.mkdir(parents=True, exist_ok=True)

        metadata = CheckpointMetadata(
            run_id=run_id,
            created_at=datetime.now().isoformat(),
            time_range_start=time_range.start.isoformat(),
            time_range_end=time_range.end.isoformat(),
            total_activities=total_activities,
            total_segments=total_segments,
        )

        # Save metadata
        metadata_file = run_dir / "metadata.json"
        metadata_file.write_text(json.dumps(metadata.to_dict(), indent=2))

        return metadata

    def save_segment_checkpoint(
        self,
        run_id: str,
        segment: ActivitySegment,
        status: SegmentStatus,
        narrative: Narrative | None = None,
        error_message: str | None = None,
    ) -> None:
        """Save a checkpoint for a segment.

        Args:
            run_id: The run ID
            segment: The activity segment
            status: Status of the segment generation
            narrative: Generated narrative (if successful)
            error_message: Error message (if failed)
        """
        checkpoint = SegmentCheckpoint(
            segment_number=segment.segment_number,
            total_segments=segment.total_segments,
            status=status,
            time_range_start=segment.time_range.start.isoformat(),
            time_range_end=segment.time_range.end.isoformat(),
            activity_count=segment.activity_count,
            narrative_text=narrative.text if narrative else None,
            error_message=error_message,
            timestamp=datetime.now().isoformat(),
        )

        run_dir = self.get_run_dir(run_id)
        checkpoint_file = run_dir / f"segment_{segment.segment_number:03d}.json"
        checkpoint_file.write_text(json.dumps(checkpoint.to_dict(), indent=2))

        # Also save the activities for this segment
        activities_file = run_dir / f"segment_{segment.segment_number:03d}_activities.json"
        activities_data = [
            {
                "timestamp": act.timestamp.isoformat(),
                "app": act.app,
                "title": act.title,
                "duration": act.duration.total_seconds(),
            }
            for act in segment.activities
        ]
        activities_file.write_text(json.dumps(activities_data, indent=2))

    def load_segment_checkpoint(
        self, run_id: str, segment_number: int
    ) -> SegmentCheckpoint | None:
        """Load a checkpoint for a specific segment.

        Args:
            run_id: The run ID
            segment_number: The segment number

        Returns:
            SegmentCheckpoint if exists, None otherwise
        """
        run_dir = self.get_run_dir(run_id)
        checkpoint_file = run_dir / f"segment_{segment_number:03d}.json"

        if not checkpoint_file.exists():
            return None

        data = json.loads(checkpoint_file.read_text())
        return SegmentCheckpoint.from_dict(data)

    def load_metadata(self, run_id: str) -> CheckpointMetadata | None:
        """Load metadata for a run.

        Args:
            run_id: The run ID

        Returns:
            CheckpointMetadata if exists, None otherwise
        """
        run_dir = self.get_run_dir(run_id)
        metadata_file = run_dir / "metadata.json"

        if not metadata_file.exists():
            return None

        data = json.loads(metadata_file.read_text())
        return CheckpointMetadata.from_dict(data)

    def get_all_checkpoints(self, run_id: str) -> list[SegmentCheckpoint]:
        """Get all checkpoints for a run.

        Args:
            run_id: The run ID

        Returns:
            List of all segment checkpoints
        """
        run_dir = self.get_run_dir(run_id)
        if not run_dir.exists():
            return []

        checkpoints = []
        for checkpoint_file in sorted(run_dir.glob("segment_*.json")):
            if "_activities" not in checkpoint_file.name:
                data = json.loads(checkpoint_file.read_text())
                checkpoints.append(SegmentCheckpoint.from_dict(data))

        return checkpoints

    def get_failed_segments(self, run_id: str) -> list[SegmentCheckpoint]:
        """Get all failed (timeout or error) segments for a run.

        Args:
            run_id: The run ID

        Returns:
            List of failed segment checkpoints
        """
        all_checkpoints = self.get_all_checkpoints(run_id)
        return [
            cp
            for cp in all_checkpoints
            if cp.status in (SegmentStatus.TIMEOUT, SegmentStatus.ERROR)
        ]

    def list_runs(self) -> list[str]:
        """List all available checkpoint runs.

        Returns:
            List of run IDs
        """
        if not self.checkpoint_dir.exists():
            return []

        return [d.name for d in self.checkpoint_dir.iterdir() if d.is_dir()]

    def cleanup_run(self, run_id: str) -> None:
        """Delete all checkpoints for a run.

        Args:
            run_id: The run ID
        """
        run_dir = self.get_run_dir(run_id)
        if run_dir.exists():
            import shutil

            shutil.rmtree(run_dir)
