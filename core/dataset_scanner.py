"""Dataset scanner for discovering image sequences in samples directory."""

from pathlib import Path
from typing import List

from models.video import Video


class DatasetScanner:
    """Scans the dataset directory to discover image sequences."""

    def __init__(self, dataset_path: str):
        """Initialize scanner.

        Args:
            dataset_path: Path to the dataset root directory
        """
        self.dataset_path = Path(dataset_path)

    def scan_all(self) -> List[Video]:
        """Scan all camera directories for image sequences.

        Returns:
            List of all Video objects found
        """
        samples_dir = self.dataset_path / "samples"
        if not samples_dir.exists():
            return []

        videos = []
        for camera_path in samples_dir.iterdir():
            if not camera_path.is_dir() or camera_path.name.startswith('.'):
                continue

            # Scan all chunk directories in this camera directory
            for chunk_path in camera_path.iterdir():
                if not chunk_path.is_dir() or chunk_path.name.startswith('.'):
                    continue
                videos.extend(self._scan_chunk_directory(str(chunk_path)))

        return videos

    def _scan_chunk_directory(self, chunk_path: str) -> List[Video]:
        """Scan a single chunk directory for image sequences.

        Args:
            chunk_path: Path to the chunk directory

        Returns:
            List of Video objects found in this chunk
        """
        chunk_dir = Path(chunk_path)
        videos = []

        # Get camera name from chunk path
        # Format: samples/camera_front_wide_120fov/camera_front_wide_120fov.chunk_0000
        camera_name = chunk_dir.parent.name
        chunk_name = chunk_dir.name

        try:
            # Each UUID directory contains an images/ subdirectory with frames
            for uuid_dir in chunk_dir.iterdir():
                if not uuid_dir.is_dir() or uuid_dir.name.startswith('.'):
                    continue

                uuid = uuid_dir.name
                images_dir = uuid_dir / "images"

                if not images_dir.exists():
                    continue

                # Create Video object for this image sequence
                video = Video.from_frame_directory(
                    frame_dir=str(images_dir),
                    camera_name=camera_name,
                    chunk_name=chunk_name,
                    uuid=uuid
                )
                videos.append(video)

        except Exception as e:
            print(f"Error scanning {chunk_path}: {e}")

        return videos

    def get_videos_by_camera(self, camera_name: str) -> List[Video]:
        """Get all videos from a specific camera.

        Args:
            camera_name: Camera name (e.g., "camera_front_wide_120fov")

        Returns:
            List of Video objects from this camera
        """
        all_videos = self.scan_all()
        return [v for v in all_videos if v.camera_name == camera_name]

    def get_available_cameras(self) -> List[str]:
        """Get list of available camera names.

        Returns:
            List of camera names
        """
        samples_dir = self.dataset_path / "samples"
        if not samples_dir.exists():
            return []

        return [d.name for d in samples_dir.iterdir() if d.is_dir() and not d.name.startswith('.')]
