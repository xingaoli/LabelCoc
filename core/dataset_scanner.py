"""Dataset scanner for discovering videos in zip files."""

import zipfile
from pathlib import Path
from typing import List

from models.video import Video


class DatasetScanner:
    """Scans the dataset directory to discover videos."""

    def __init__(self, dataset_path: str):
        """Initialize scanner.

        Args:
            dataset_path: Path to the dataset root directory
        """
        self.dataset_path = Path(dataset_path)

    def scan_all(self) -> List[Video]:
        """Scan all camera directories for videos.

        Returns:
            List of all Video objects found
        """
        camera_dir = self.dataset_path / "camera"
        if not camera_dir.exists():
            return []

        videos = []
        for camera_path in camera_dir.iterdir():
            if not camera_path.is_dir() or camera_path.name.startswith('.'):
                continue

            # Scan all zip files in this camera directory
            for zip_path in camera_path.glob("*.zip"):
                videos.extend(self._scan_zip_file(str(zip_path)))

        return videos

    def _scan_zip_file(self, zip_path: str) -> List[Video]:
        """Scan a single zip file for videos.

        Args:
            zip_path: Path to the zip file

        Returns:
            List of Video objects found in this zip
        """
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                filenames = zf.namelist()
                return Video.from_zip_contents(zip_path, filenames)
        except Exception as e:
            print(f"Error scanning {zip_path}: {e}")
            return []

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
        camera_dir = self.dataset_path / "camera"
        if not camera_dir.exists():
            return []

        return [d.name for d in camera_dir.iterdir() if d.is_dir() and not d.name.startswith('.')]
