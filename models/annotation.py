"""Annotation data models."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class Annotation:
    """Represents a single frame annotation.

    Attributes:
        frame_number: Frame number in the video
        timestamp: Timestamp in seconds
        text: Annotation text (behavior reasoning)
        created_at: Creation timestamp
    """

    frame_number: int
    timestamp: float
    text: str
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "frame_number": self.frame_number,
            "timestamp": self.timestamp,
            "text": self.text,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Annotation":
        """Create from dictionary."""
        created_at = data.get("created_at")
        if created_at:
            created_at = datetime.fromisoformat(created_at)
        else:
            created_at = datetime.now()

        return cls(
            frame_number=data["frame_number"],
            timestamp=data["timestamp"],
            text=data["text"],
            created_at=created_at,
        )


@dataclass
class AnnotationFile:
    """Represents a complete annotation file for a video.

    Attributes:
        video_id: Unique identifier (UUID) of the video
        camera_name: Camera name (e.g., "camera_front_wide_120fov")
        video_path: Path to the video file (zip or direct)
        created_at: File creation timestamp
        updated_at: Last update timestamp
        annotator: Username of the annotator
        annotations: List of annotations
    """

    video_id: str
    camera_name: str
    video_path: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    annotator: str = "anonymous"
    annotations: List[Annotation] = field(default_factory=list)

    def add_annotation(
        self,
        frame_number: int,
        timestamp: float,
        text: str,
    ) -> Annotation:
        """Add a new annotation.

        Args:
            frame_number: Frame number
            timestamp: Timestamp in seconds
            text: Annotation text

        Returns:
            The created Annotation object
        """
        annotation = Annotation(
            frame_number=frame_number,
            timestamp=timestamp,
            text=text,
        )
        self.annotations.append(annotation)
        self.updated_at = datetime.now()
        return annotation

    def remove_annotation(self, frame_number: int) -> bool:
        """Remove annotation by frame number.

        Args:
            frame_number: Frame number to remove

        Returns:
            True if removed, False if not found
        """
        for i, ann in enumerate(self.annotations):
            if ann.frame_number == frame_number:
                self.annotations.pop(i)
                self.updated_at = datetime.now()
                return True
        return False

    def get_annotation(self, frame_number: int) -> Optional[Annotation]:
        """Get annotation by frame number.

        Args:
            frame_number: Frame number

        Returns:
            Annotation object or None if not found
        """
        for ann in self.annotations:
            if ann.frame_number == frame_number:
                return ann
        return None

    def get_annotations_in_range(
        self, start_frame: int, end_frame: int
    ) -> List[Annotation]:
        """Get all annotations within a frame range.

        Args:
            start_frame: Start frame (inclusive)
            end_frame: End frame (inclusive)

        Returns:
            List of annotations in range
        """
        return [
            ann
            for ann in self.annotations
            if start_frame <= ann.frame_number <= end_frame
        ]

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "video_id": self.video_id,
            "camera_name": self.camera_name,
            "video_path": self.video_path,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "annotator": self.annotator,
            "annotations": [ann.to_dict() for ann in self.annotations],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AnnotationFile":
        """Create from dictionary."""
        created_at = datetime.fromisoformat(data["created_at"])
        updated_at = datetime.fromisoformat(data["updated_at"])

        annotations = [Annotation.from_dict(ann) for ann in data.get("annotations", [])]

        return cls(
            video_id=data["video_id"],
            camera_name=data["camera_name"],
            video_path=data["video_path"],
            created_at=created_at,
            updated_at=updated_at,
            annotator=data.get("annotator", "anonymous"),
            annotations=annotations,
        )
