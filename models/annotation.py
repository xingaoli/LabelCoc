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


@dataclass
class MetaActionKeyframe:
    """Represents a single meta-action keyframe annotation.

    Attributes:
        frame_index: Frame index in the video
        timestamp_us: Timestamp in microseconds
        timestamp_sec: Timestamp in seconds
        long_action: Longitudinal action description (e.g., "Gentle accelerate")
        lat_action: Lateral action description (e.g., "Go straight")
        speed: Speed in m/s
        acceleration: Acceleration in m/s²
        curvature: Path curvature in 1/m
    """

    frame_index: int
    timestamp_us: int
    timestamp_sec: float
    long_action: str
    lat_action: str
    speed: float
    acceleration: float
    curvature: float

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "frame_index": self.frame_index,
            "timestamp_us": self.timestamp_us,
            "timestamp_sec": self.timestamp_sec,
            "long_action": self.long_action,
            "lat_action": self.lat_action,
            "speed": self.speed,
            "acceleration": self.acceleration,
            "curvature": self.curvature,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MetaActionKeyframe":
        """Create from dictionary."""
        # Support both old 'yaw_rate' field and new 'curvature' field for backward compatibility
        curvature = data.get("curvature", data.get("yaw_rate", 0.0))
        return cls(
            frame_index=data["frame_index"],
            timestamp_us=data["timestamp_us"],
            timestamp_sec=data["timestamp_sec"],
            long_action=data["long_action"],
            lat_action=data["lat_action"],
            speed=data["speed"],
            acceleration=data["acceleration"],
            curvature=curvature,
        )


@dataclass
class MetaActionFile:
    """Represents a complete meta-action annotation file for a video.

    Attributes:
        video_uuid: Unique identifier (UUID) of the video
        num_frames: Total number of frames in the video
        num_keyframes: Number of keyframes
        keyframes: List of meta-action keyframes
        action_statistics: Statistics about actions (longitudinal, lateral, etc.)
        keyframe_indices: Indices of keyframes by type
        smooth_data: Per-frame raw data (timestamp_sec, speed, acceleration, yaw_rate)
    """

    video_uuid: str
    num_frames: int
    num_keyframes: int
    keyframes: List[MetaActionKeyframe]
    action_statistics: dict
    keyframe_indices: dict
    smooth_data: dict = None  # type: ignore

    def __post_init__(self):
        """Initialize smooth_data as empty dict if not provided."""
        if self.smooth_data is None:
            self.smooth_data = {}

    def get_keyframe(self, frame_index: int) -> Optional[MetaActionKeyframe]:
        """Get keyframe by frame index.

        Args:
            frame_index: Frame index

        Returns:
            MetaActionKeyframe if found, None otherwise
        """
        for kf in self.keyframes:
            if kf.frame_index == frame_index:
                return kf
        return None

    def has_keyframe_at(self, frame_index: int) -> bool:
        """Check if a keyframe exists at the given frame index.

        Args:
            frame_index: Frame index

        Returns:
            True if keyframe exists, False otherwise
        """
        return self.get_keyframe(frame_index) is not None

    def add_keyframe(self, keyframe: MetaActionKeyframe):
        """Add a new keyframe.

        Args:
            keyframe: MetaActionKeyframe to add
        """
        # Remove existing keyframe at same frame if exists
        self.keyframes = [kf for kf in self.keyframes if kf.frame_index != keyframe.frame_index]
        # Add new keyframe
        self.keyframes.append(keyframe)
        # Sort by frame index
        self.keyframes.sort(key=lambda kf: kf.frame_index)
        # Update count
        self.num_keyframes = len(self.keyframes)

    def get_raw_data_at_frame(self, frame_index: int) -> dict:
        """Get per-frame raw data (speed, acceleration, curvature, long_action, lat_action).

        Args:
            frame_index: Frame index

        Returns:
            Dict with 'speed', 'acceleration', 'curvature', 'long_action', 'lat_action' values, or None if not available
        """
        if not self.smooth_data:
            return None

        # Get the timestamp_sec at frame_index from smooth_data
        timestamp_sec_list = self.smooth_data.get('timestamp_sec', [])
        if frame_index >= len(timestamp_sec_list):
            return None

        # Support both old 'yaw_rate' and new 'curvature' in smooth_data
        curvature_list = self.smooth_data.get('curvature', self.smooth_data.get('yaw_rate', []))

        return {
            'speed': self.smooth_data.get('speed', [])[frame_index],
            'acceleration': self.smooth_data.get('acceleration', [])[frame_index],
            'curvature': curvature_list[frame_index] if frame_index < len(curvature_list) else 0.0,
            'long_action': self.smooth_data.get('long_action', [])[frame_index],
            'lat_action': self.smooth_data.get('lat_action', [])[frame_index],
        }

    def remove_keyframe(self, frame_index: int) -> bool:
        """Remove keyframe at frame index.

        Args:
            frame_index: Frame index

        Returns:
            True if removed, False if not found
        """
        initial_count = len(self.keyframes)
        self.keyframes = [kf for kf in self.keyframes if kf.frame_index != frame_index]
        self.num_keyframes = len(self.keyframes)
        return len(self.keyframes) < initial_count

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "video_uuid": self.video_uuid,
            "num_frames": self.num_frames,
            "num_keyframes": self.num_keyframes,
            "keyframes": [kf.to_dict() for kf in self.keyframes],
            "action_statistics": self.action_statistics,
            "keyframe_indices": self.keyframe_indices,
            "smooth_data": self.smooth_data,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MetaActionFile":
        """Create from dictionary."""
        keyframes = [MetaActionKeyframe.from_dict(kf) for kf in data.get("keyframes", [])]

        return cls(
            video_uuid=data["video_uuid"],
            num_frames=data["num_frames"],
            num_keyframes=data["num_keyframes"],
            keyframes=keyframes,
            action_statistics=data.get("action_statistics", {}),
            keyframe_indices=data.get("keyframe_indices", {}),
            smooth_data=data.get("smooth_data", {}),
        )
