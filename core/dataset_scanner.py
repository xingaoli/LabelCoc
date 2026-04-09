"""Dataset scanner for discovering clips from raw PhysicalAI dataset."""

from pathlib import Path
from typing import List, Optional

import pandas as pd

from models.video import Video

# Default cache root for extracted data
CACHE_ROOT = Path("/tmp/labelcoc_cache")

# Primary camera used for clip listing
PRIMARY_CAMERA = "camera_front_wide_120fov"

# All cameras supported by the UI
ALL_CAMERAS = [
    "camera_cross_left_120fov",
    "camera_front_wide_120fov",
    "camera_cross_right_120fov",
    "camera_rear_left_70fov",
    "camera_rear_tele_30fov",
    "camera_rear_right_70fov",
]


class DatasetScanner:
    """Scans the raw PhysicalAI dataset using clip_index.parquet."""

    def __init__(self, dataset_path: str, cache_root: str = ""):
        """Initialize scanner.

        Args:
            dataset_path: Path to the raw dataset root directory
            cache_root: Path to cache directory for extracted data
        """
        self.dataset_path = Path(dataset_path)
        self.cache_root = Path(cache_root) if cache_root else CACHE_ROOT
        self.clip_index: Optional[pd.DataFrame] = None

    def scan_all(self) -> List[Video]:
        """Scan clip_index.parquet and return Video objects for the primary camera.

        Returns:
            List of Video objects with frame_dir pointing to cache paths
        """
        self._load_clip_index()
        if self.clip_index is None:
            return []

        # Find available chunks from the primary camera's zip files
        camera_dir = self.dataset_path / "camera" / PRIMARY_CAMERA
        if not camera_dir.exists():
            return []

        available_chunk_ids = list()
        for zip_file in camera_dir.glob("*.zip"):
            # Parse chunk_id from filename: camera_front_wide_120fov.chunk_0000.zip
            stem = zip_file.stem
            if "chunk_" in stem:
                chunk_id = int(stem.split("chunk_")[1])
                available_chunk_ids.append(chunk_id)

        # Filter valid clips in available chunks
        valid_clips = self.clip_index[
            (self.clip_index['clip_is_valid'] == True) &
            (self.clip_index['chunk'].isin(available_chunk_ids))
        ]

        videos = []
        for clip_id, row in valid_clips.iterrows():
            chunk_id = int(row['chunk'])
            chunk_name = f"{PRIMARY_CAMERA}.chunk_{chunk_id:04d}"
            frame_dir = str(
                self.cache_root / "samples" / PRIMARY_CAMERA / chunk_name / str(clip_id) / "images"
            )
            videos.append(Video(
                uuid=str(clip_id),
                camera_name=PRIMARY_CAMERA,
                frame_dir=frame_dir,
                chunk_name=chunk_name,
                chunk_id=chunk_id,
            ))

        return videos

    def get_available_chunks(self) -> List[int]:
        """Get list of available chunk IDs.

        Returns:
            Sorted list of chunk IDs
        """
        camera_dir = self.dataset_path / "camera" / PRIMARY_CAMERA
        if not camera_dir.exists():
            return []

        chunk_ids = []
        for zip_file in camera_dir.glob("*.zip"):
            stem = zip_file.stem
            if "chunk_" in stem:
                chunk_id = int(stem.split("chunk_")[1])
                chunk_ids.append(chunk_id)
        return sorted(chunk_ids)

    def get_chunk_id_for_clip(self, uuid: str) -> Optional[int]:
        """Get the chunk ID for a given clip UUID.

        Args:
            uuid: Clip UUID

        Returns:
            Chunk ID, or None if not found
        """
        self._load_clip_index()
        if self.clip_index is None:
            return None

        if uuid in self.clip_index.index:
            return int(self.clip_index.loc[uuid, 'chunk'])
        return None

    def get_cache_frame_dir(self, uuid: str, camera_name: str, chunk_id: int) -> Path:
        """Get the cache frame directory path for a clip.

        Args:
            uuid: Clip UUID
            camera_name: Camera name
            chunk_id: Chunk number

        Returns:
            Path to the images directory in cache
        """
        chunk_name = f"{camera_name}.chunk_{chunk_id:04d}"
        return self.cache_root / "samples" / camera_name / chunk_name / uuid / "images"

    def is_clip_cached(self, uuid: str, chunk_id: int, camera_name: str = None) -> bool:
        """Check if a clip's frames are already extracted in cache.

        Args:
            uuid: Clip UUID
            chunk_id: Chunk number
            camera_name: Camera to check (defaults to PRIMARY_CAMERA)

        Returns:
            True if cached frames exist with >= 201 frames
        """
        if camera_name is None:
            camera_name = PRIMARY_CAMERA

        frame_dir = self.get_cache_frame_dir(uuid, camera_name, chunk_id)
        if not frame_dir.exists():
            return False

        frame_count = len(list(frame_dir.glob("frame_*.jpg")))
        return frame_count >= 201

    def _load_clip_index(self):
        """Load clip_index.parquet from dataset."""
        if self.clip_index is not None:
            return

        clip_index_path = self.dataset_path / "clip_index.parquet"
        if clip_index_path.exists():
            self.clip_index = pd.read_parquet(clip_index_path)
