"""Video metadata models."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class Video:
    """Represents a video/image sequence in the dataset.

    Attributes:
        uuid: Unique identifier
        camera_name: Camera name (e.g., "camera_front_wide_120fov")
        frame_dir: Path to the directory containing image frames
        chunk_name: Chunk directory name (e.g., "camera_front_wide_120fov.chunk_0000")
        chunk_id: Chunk number (e.g., 0 for chunk_0000)
    """

    uuid: str
    camera_name: str
    frame_dir: str
    chunk_name: str
    chunk_id: int = 0

    @property
    def annotation_filename(self) -> str:
        """Get the annotation filename for this video."""
        return f"{self.uuid}.json"

    @property
    def annotation_path(self) -> Path:
        """Get the full path to the annotation file."""
        from utils.data_loaders import LABELS_DIR
        return LABELS_DIR / "coc" / self.annotation_filename

    @classmethod
    def from_frame_directory(cls, frame_dir: str, camera_name: str, chunk_name: str, uuid: str) -> "Video":
        """Create Video object from frame directory.

        Args:
            frame_dir: Path to the frame directory
            camera_name: Camera name
            chunk_name: Chunk directory name
            uuid: Unique identifier

        Returns:
            Video object
        """
        return cls(
            uuid=uuid,
            camera_name=camera_name,
            frame_dir=frame_dir,
            chunk_name=chunk_name,
        )

    def __str__(self) -> str:
        """String representation."""
        return f"Video({self.uuid}, {self.camera_name})"
