"""CoC (Chain of Causation) annotation manager for CRUD operations on CoC annotations."""

import json
from pathlib import Path
from typing import Optional

from models.annotation import CocFile, CocKeyframe


class CocManager:
    """Manages CoC annotation file operations with layered storage.

    Layered storage:
    - base_dir (coc/): Original data, read-only
    - edit_dir (coc_edit/): User edits, writable
    - Load priority: edit_dir > base_dir
    """

    def __init__(self, labels_dir: Optional[str] = None):
        """Initialize CoC manager.

        Args:
            labels_dir: Root labels directory. If None, uses default from data_loaders.
        """
        if labels_dir is None:
            from utils.data_loaders import LABELS_DIR
            labels_dir = str(LABELS_DIR)

        labels_path = Path(labels_dir)

        # Original data directory (read-only)
        self.base_dir = labels_path / "coc"
        # Edit layer directory (writable)
        self.edit_dir = labels_path / "coc_edit"

        self.current_data: Optional[CocFile] = None
        self.current_chunk: Optional[str] = None
        self.current_uuid: Optional[str] = None
        self.is_edited: bool = False

    def load(self, video_uuid: str) -> Optional[CocFile]:
        """Load CoC file for a video using layered read logic.

        Layered logic:
        1. First check coc_edit/ for the file
        2. If not found, check coc/
        3. Parse JSON and return CocFile

        Args:
            video_uuid: UUID of the video

        Returns:
            CocFile if found, None otherwise
        """
        self.current_uuid = self._normalize_uuid(video_uuid)
        self.current_chunk = None
        self.is_edited = False
        self.current_data = None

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

    def _load_from_directory(self, directory: Path, video_uuid: str) -> tuple[Optional[CocFile], Optional[str]]:
        """Load CoC file from a specific directory.

        Searches through coc.chunk_* subdirectories for {uuid}.coc.json.

        Args:
            directory: Directory to search in
            video_uuid: Normalized video UUID

        Returns:
            Tuple of (CocFile or None, chunk name or None)
        """
        if not directory.exists():
            return None, None

        for chunk_dir in directory.glob("coc.chunk_*"):
            if not chunk_dir.is_dir():
                continue

            filename = f"{video_uuid}.coc.json"
            file_path = chunk_dir / filename

            if file_path.exists():
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        coc_file = CocFile.from_dict(data)
                        chunk_name = chunk_dir.name
                        return coc_file, chunk_name
                except Exception as e:
                    print(f"Error loading CoC from {file_path}: {e}")
                    continue

        return None, None

    def save(self) -> bool:
        """Save current CoC file to edit layer.

        The file is saved to coc_edit/{current_chunk}/{uuid}.coc.json.
        Original files in coc/ are never modified.
        Edit version does NOT include inference_timestamps.

        Returns:
            True if saved successfully, False otherwise
        """
        if not self.current_data or not self.current_uuid or not self.current_chunk:
            return False

        try:
            chunk_dir = self.edit_dir / self.current_chunk
            chunk_dir.mkdir(parents=True, exist_ok=True)

            filename = f"{self.current_uuid}.coc.json"
            file_path = chunk_dir / filename

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(self.current_data.to_dict(), f, indent=2, ensure_ascii=False)

            self.is_edited = True
            return True

        except Exception as e:
            print(f"Error saving CoC: {e}")
            return False

    def create_new(self, video_uuid: str, chunk_id: int, num_frames: int = 201):
        """Create a new empty CoC file for a video.

        Args:
            video_uuid: UUID of the video
            chunk_id: Chunk ID for directory structure
            num_frames: Total number of frames (default 201 for 10Hz * 20.1s)
        """
        self.current_uuid = self._normalize_uuid(video_uuid)
        self.current_chunk = f"coc.chunk_{chunk_id:04d}"
        self.is_edited = True

        self.current_data = CocFile(
            video_uuid=self.current_uuid,
            clip_id=self.current_uuid,
            num_keyframes=0,
            keyframes=[],
        )

    def add_keyframe(
        self,
        frame_index: int,
        timestamp_us: int,
        timestamp_sec: float,
        cot: str,
    ) -> CocKeyframe:
        """Add a new keyframe.

        Args:
            frame_index: Frame index
            timestamp_us: Timestamp in microseconds
            timestamp_sec: Timestamp in seconds
            cot: Chain of Causation text

        Returns:
            Created CocKeyframe object
        """
        if not self.current_data:
            raise RuntimeError("No CoC file loaded. Call load() or create_new() first.")

        # Auto-increment keyframe_index: max existing + 1, or 0 if empty
        existing_indices = [kf.keyframe_index for kf in self.current_data.keyframes if kf.keyframe_index >= 0]
        next_index = (max(existing_indices) + 1) if existing_indices else 0

        keyframe = CocKeyframe(
            frame_index=frame_index,
            keyframe_index=next_index,
            timestamp_us=timestamp_us,
            timestamp_sec=timestamp_sec,
            long_action="",
            lat_action="",
            cot=cot,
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

        return self.current_data.remove_keyframe(frame_index)

    def get_keyframe(self, frame_index: int) -> Optional[CocKeyframe]:
        """Get keyframe at frame index.

        Args:
            frame_index: Frame index

        Returns:
            CocKeyframe if found, None otherwise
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

    def get_all_keyframes(self) -> list[CocKeyframe]:
        """Get all keyframes from current file.

        Returns:
            List of all keyframes
        """
        if not self.current_data:
            return []

        return self.current_data.keyframes

    def _normalize_uuid(self, video_uuid: str) -> str:
        """Normalize video UUID by removing legacy .egomotion suffix if present.

        Args:
            video_uuid: Video UUID (possibly with legacy .egomotion suffix)

        Returns:
            Normalized UUID without .egomotion suffix
        """
        if video_uuid.endswith(".egomotion"):
            return video_uuid[:-9]
        return video_uuid

    def is_loaded(self) -> bool:
        """Check if CoC data is loaded.

        Returns:
            True if data is loaded
        """
        return self.current_data is not None
