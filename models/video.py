"""Video metadata models."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class Video:
    """Represents a video in the dataset.

    Attributes:
        uuid: Unique identifier (extracted from filename)
        camera_name: Camera name (e.g., "camera_front_wide_120fov")
        zip_path: Path to the zip file containing this video
        video_filename: Name of the video file in the zip
        timestamps_filename: Name of the timestamps file in the zip
        blurred_boxes_filename: Name of the blurred boxes file in the zip
    """

    uuid: str
    camera_name: str
    zip_path: str
    video_filename: str
    timestamps_filename: Optional[str] = None
    blurred_boxes_filename: Optional[str] = None

    @property
    def annotation_filename(self) -> str:
        """Get the annotation filename for this video."""
        return f"{self.uuid}.json"

    @property
    def annotation_path(self) -> Path:
        """Get the full path to the annotation file."""
        return Path("labels/coc") / self.annotation_filename

    @classmethod
    def from_zip_contents(cls, zip_path: str, filenames: list[str]) -> list["Video"]:
        """Create Video objects from zip file contents.

        Args:
            zip_path: Path to the zip file
            filenames: List of filenames in the zip

        Returns:
            List of Video objects
        """
        videos = []

        # Group files by UUID
        video_groups = {}
        for filename in filenames:
            if not filename.endswith(".mp4"):
                continue

            # Extract UUID from filename: UUID.camera_name.mp4
            parts = Path(filename).stem.split(".", 1)
            if len(parts) != 2:
                continue

            uuid, camera_name = parts
            if uuid not in video_groups:
                video_groups[uuid] = {"camera_name": camera_name, "video": filename}

            # Find associated files
            if filename.endswith(".timestamps.parquet"):
                video_groups[uuid]["timestamps"] = filename
            elif filename.endswith(".blurred_boxes.parquet"):
                video_groups[uuid]["blurred_boxes"] = filename

        # Create Video objects
        for uuid, files in video_groups.items():
            videos.append(
                cls(
                    uuid=uuid,
                    camera_name=files["camera_name"],
                    zip_path=zip_path,
                    video_filename=files["video"],
                    timestamps_filename=files.get("timestamps"),
                    blurred_boxes_filename=files.get("blurred_boxes"),
                )
            )

        return videos

    def __str__(self) -> str:
        """String representation."""
        return f"Video({self.uuid}, {self.camera_name})"
