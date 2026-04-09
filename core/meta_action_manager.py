"""Meta-action annotation manager for CRUD operations on meta-action annotations."""

import json
from pathlib import Path
from typing import Optional

from models.annotation import MetaActionFile, MetaActionKeyframe


class MetaActionManager:
    """Manages meta-action annotation file operations with layered storage."""

    def __init__(self, labels_dir: Optional[str] = None):
        """Initialize meta-action manager.

        Args:
            labels_dir: Root labels directory. If None, uses default from data_loaders
        """
        if labels_dir is None:
            from utils.data_loaders import LABELS_DIR
            labels_dir = str(LABELS_DIR)

        labels_path = Path(labels_dir)

        # Original data directory (read-only)
        self.base_dir = labels_path / "meta_actions"
        # Edit layer directory (writable)
        self.edit_dir = labels_path / "meta_actions_edit"

        self.current_data: Optional[MetaActionFile] = None
        self.current_chunk: Optional[str] = None
        self.current_uuid: Optional[str] = None
        self.is_edited: bool = False  # Whether current data is from edit layer

    def load(self, video_uuid: str) -> Optional[MetaActionFile]:
        """Load meta-action file for a video using layered read logic.

        Layered logic:
        1. First check meta_actions_edit/ for the file
        2. If not found, check meta_actions/
        3. Parse JSON and return MetaActionFile

        Args:
            video_uuid: UUID of the video (with or without .egomotion suffix)

        Returns:
            MetaActionFile if found, None otherwise
        """
        self.current_uuid = self._normalize_uuid(video_uuid)
        self.current_chunk = None
        self.is_edited = False
        self.current_data = None  # Clear previous data

        # Try edit layer first
        data, chunk = self._load_from_directory(self.edit_dir, self.current_uuid)
        if data:
            self.current_data = data
            self.current_chunk = chunk
            self.is_edited = True
            return self.current_data

        # Try base layer
        data, chunk = self._load_from_directory(self.base_dir, self.current_uuid)
        if data:
            self.current_data = data
            self.current_chunk = chunk
            self.is_edited = False
            return self.current_data

        return None

    def _load_from_directory(self, directory: Path, video_uuid: str) -> tuple[Optional[MetaActionFile], Optional[str]]:
        """Load meta-action file from a specific directory.

        Args:
            directory: Directory to search in
            video_uuid: Normalized video UUID

        Returns:
            Tuple of (MetaActionFile or None, chunk name or None)
        """
        if not directory.exists():
            return None, None

        # Search through all chunk directories
        for chunk_dir in directory.glob("meta_actions.chunk_*"):
            if not chunk_dir.is_dir():
                continue

            # Build filename (no egomotion suffix)
            filename = f"{video_uuid}.meta_actions.json"
            file_path = chunk_dir / filename

            if file_path.exists():
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        meta_action_file = MetaActionFile.from_dict(data)
                        chunk_name = chunk_dir.name
                        return meta_action_file, chunk_name
                except Exception as e:
                    print(f"Error loading meta-action from {file_path}: {e}")
                    continue

        return None, None

    def save(self) -> bool:
        """Save current meta-action file to edit layer.

        The file is saved to meta_actions_edit/{current_chunk}/{current_uuid}.meta_actions.json
        Original files in meta_actions/ are never modified.

        Edit version does NOT include action_statistics and keyframe_indices fields,
        only the basic keyframe information.

        Returns:
            True if saved successfully, False otherwise
        """
        if not self.current_data or not self.current_uuid or not self.current_chunk:
            return False

        try:
            # Create edit directory structure if it doesn't exist
            chunk_dir = self.edit_dir / self.current_chunk
            chunk_dir.mkdir(parents=True, exist_ok=True)

            # Build file path (no egomotion suffix)
            filename = f"{self.current_uuid}.meta_actions.json"
            file_path = chunk_dir / filename

            # Create simplified dict without action_statistics and keyframe_indices
            # but preserve smooth_data for per-frame raw data access
            data = {
                "video_uuid": self.current_data.video_uuid,
                "num_frames": self.current_data.num_frames,
                "num_keyframes": len(self.current_data.keyframes),
                "keyframes": [kf.to_dict() for kf in self.current_data.keyframes],
                "action_statistics": {},
                "keyframe_indices": {},
                "smooth_data": self.current_data.smooth_data if self.current_data.smooth_data else {},
            }

            # Save to JSON
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            self.is_edited = True
            return True

        except Exception as e:
            print(f"Error saving meta-action: {e}")
            return False

    def get_raw_data_at_frame(self, frame_index: int) -> Optional[dict]:
        """Get per-frame raw data (speed, acceleration, yaw_rate).

        Args:
            frame_index: Frame index

        Returns:
            Dict with 'speed', 'acceleration', 'yaw_rate' values, or None if not available
        """
        if not self.current_data:
            return None
        return self.current_data.get_raw_data_at_frame(frame_index)

    def get_keyframe(self, frame_index: int) -> Optional[MetaActionKeyframe]:
        """Get keyframe at frame index.

        Args:
            frame_index: Frame index

        Returns:
            MetaActionKeyframe if found, None otherwise
        """
        if not self.current_data:
            return None

        return self.current_data.get_keyframe(frame_index)

    def has_keyframe_at(self, frame_index: int) -> bool:
        """Check if a keyframe exists at the given frame index.

        Args:
            frame_index: Frame index

        Returns:
            True if keyframe exists, False otherwise
        """
        if not self.current_data:
            return False

        return self.current_data.has_keyframe_at(frame_index)

    def create_new(self, video_uuid: str, chunk_id: int, num_frames: int = 201):
        """Create a new empty meta-action file for a video.

        This is used when a video has no existing meta-action annotation
        and the user wants to add keyframes.

        Args:
            video_uuid: UUID of the video
            chunk_id: Chunk ID for directory structure
            num_frames: Total number of frames (default 201 for 10Hz * 20.1s)
        """
        self.current_uuid = self._normalize_uuid(video_uuid)
        self.current_chunk = f"meta_actions.chunk_{chunk_id:04d}"
        self.is_edited = True

        self.current_data = MetaActionFile(
            video_uuid=self.current_uuid,
            num_frames=num_frames,
            num_keyframes=0,
            keyframes=[],
            action_statistics={},
            keyframe_indices={},
            smooth_data={},
        )

    def add_keyframe(
        self,
        frame_index: int,
        timestamp_us: int,
        speed: float,
        acceleration: float,
        curvature: float,
        long_action: str = "",
        lat_action: str = ""
    ) -> MetaActionKeyframe:
        """Add a new keyframe.

        Args:
            frame_index: Frame index
            timestamp_us: Timestamp in microseconds
            speed: Speed in m/s
            acceleration: Acceleration in m/s²
            curvature: Path curvature in 1/m
            long_action: Longitudinal action description (default empty)
            lat_action: Lateral action description (default empty)

        Returns:
            Created MetaActionKeyframe object
        """
        if not self.current_data:
            raise RuntimeError("No meta-action file loaded. Call load() or create_new() first.")

        timestamp_sec = timestamp_us / 1_000_000.0

        keyframe = MetaActionKeyframe(
            frame_index=frame_index,
            timestamp_us=timestamp_us,
            timestamp_sec=timestamp_sec,
            long_action=long_action,
            lat_action=lat_action,
            speed=speed,
            acceleration=acceleration,
            curvature=curvature,
        )

        self.current_data.add_keyframe(keyframe)

        return keyframe

    def remove_keyframe(self, frame_index: int) -> bool:
        """Remove keyframe at frame index.

        Args:
            frame_index: Frame index

        Returns:
            True if removed, False if not found
        """
        if not self.current_data:
            return False

        removed = self.current_data.remove_keyframe(frame_index)

        return removed

    def get_all_keyframes(self) -> list[MetaActionKeyframe]:
        """Get all keyframes from current file.

        Returns:
            List of all keyframes
        """
        if not self.current_data:
            return []

        return self.current_data.keyframes

    def _update_statistics(self):
        """Update action_statistics and keyframe_indices after modifications."""
        if not self.current_data:
            return

        # Update num_keyframes
        self.current_data.num_keyframes = len(self.current_data.keyframes)

        # Build keyframe indices by type
        long_indices = [kf.frame_index for kf in self.current_data.keyframes if kf.long_action]
        lat_indices = [kf.frame_index for kf in self.current_data.keyframes if kf.lat_action]
        combined_indices = sorted(set(long_indices + lat_indices))

        self.current_data.keyframe_indices = {
            "longitudinal": long_indices,
            "lateral": lat_indices,
            "combined": combined_indices,
        }

        # Calculate action statistics
        long_actions = {}
        lat_actions = {}

        for kf in self.current_data.keyframes:
            if kf.long_action:
                long_actions[kf.long_action] = long_actions.get(kf.long_action, 0) + 1
            if kf.lat_action:
                lat_actions[kf.lat_action] = lat_actions.get(kf.lat_action, 0) + 1

        self.current_data.action_statistics = {
            "longitudinal": long_actions,
            "lateral": lat_actions,
            "total_longitudinal": sum(long_actions.values()),
            "total_lateral": sum(lat_actions.values()),
        }

    def _normalize_uuid(self, video_uuid: str) -> str:
        """Normalize video UUID by removing legacy .egomotion suffix if present.

        Note: Current file format is {uuid}.meta_actions.json (no egomotion suffix).
        This method handles backward compatibility with old format.

        Args:
            video_uuid: Video UUID (possibly with legacy .egomotion suffix)

        Returns:
            Normalized UUID without .egomotion suffix
        """
        if video_uuid.endswith(".egomotion"):
            return video_uuid[:-9]  # Remove ".egomotion"
        return video_uuid

    def is_loaded(self) -> bool:
        """Check if meta-action data is loaded.

        Returns:
            True if data is loaded
        """
        return self.current_data is not None
