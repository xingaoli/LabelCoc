"""Annotation data models."""

from dataclasses import dataclass, field
from typing import List, Optional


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


@dataclass
class CocKeyframe:
    """Represents a single CoC (Chain of Causation) keyframe annotation.

    Attributes:
        frame_index: Frame index in the video
        keyframe_index: Original keyframe sequence number (may be -1 for user-created)
        timestamp_us: Timestamp in microseconds
        timestamp_sec: Timestamp in seconds
        long_action: Longitudinal action description (may be empty)
        lat_action: Lateral action description (may be empty)
        cot: Chain of Causation text (the actual CoC annotation)
    """

    frame_index: int
    keyframe_index: int = -1
    timestamp_us: int = 0
    timestamp_sec: float = 0.0
    long_action: str = ""
    lat_action: str = ""
    cot: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization (without inference_timestamps)."""
        return {
            "keyframe_index": self.keyframe_index,
            "keyframe_timestamp_us": self.timestamp_us,
            "keyframe_timestamp_sec": self.timestamp_sec,
            "frame_index": self.frame_index,
            "long_action": self.long_action,
            "lat_action": self.lat_action,
            "cot": self.cot,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CocKeyframe":
        """Create from dictionary."""
        return cls(
            keyframe_index=data.get("keyframe_index", -1),
            timestamp_us=data.get("keyframe_timestamp_us", data.get("timestamp_us", 0)),
            timestamp_sec=data.get("keyframe_timestamp_sec", data.get("timestamp_sec", 0.0)),
            frame_index=data.get("frame_index", 0),
            long_action=data.get("long_action", ""),
            lat_action=data.get("lat_action", ""),
            cot=data.get("cot", ""),
        )


@dataclass
class CocFile:
    """Represents a complete CoC annotation file for a video.

    Attributes:
        video_uuid: Unique identifier (UUID) of the video
        clip_id: Clip ID (same as video_uuid in most cases)
        num_keyframes: Number of keyframes
        keyframes: List of CoC keyframes
    """

    video_uuid: str
    clip_id: str = ""
    num_keyframes: int = 0
    keyframes: List[CocKeyframe] = field(default_factory=list)

    def get_keyframe(self, frame_index: int) -> Optional[CocKeyframe]:
        """Get keyframe by frame index.

        Args:
            frame_index: Frame index

        Returns:
            CocKeyframe if found, None otherwise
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

    def add_keyframe(self, keyframe: CocKeyframe):
        """Add a new keyframe (replaces existing at same frame if any).

        Args:
            keyframe: CocKeyframe to add
        """
        self.keyframes = [kf for kf in self.keyframes if kf.frame_index != keyframe.frame_index]
        self.keyframes.append(keyframe)
        self.keyframes.sort(key=lambda kf: kf.frame_index)
        self.num_keyframes = len(self.keyframes)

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
        """Convert to dictionary for JSON serialization (without inference_timestamps)."""
        return {
            "clip_id": self.clip_id,
            "video_uuid": self.video_uuid,
            "num_keyframes": self.num_keyframes,
            "keyframe_coc_results": [kf.to_dict() for kf in self.keyframes],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CocFile":
        """Create from dictionary."""
        keyframes = [
            CocKeyframe.from_dict(kf) for kf in data.get("keyframe_coc_results", [])
        ]

        return cls(
            video_uuid=data.get("video_uuid", data.get("clip_id", "")),
            clip_id=data.get("clip_id", ""),
            num_keyframes=data.get("num_keyframes", len(keyframes)),
            keyframes=keyframes,
        )
