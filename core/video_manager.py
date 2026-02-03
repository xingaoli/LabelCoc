"""Video manager for loading and managing video files."""

import tempfile
import zipfile
from pathlib import Path
from typing import Optional

import cv2
import numpy as np


class VideoManager:
    """Manages video loading and frame extraction."""

    def __init__(self):
        """Initialize video manager."""
        self.current_video = None
        self.current_capture = None
        self.temp_video_path = None
        self.fps = 30.0  # Default FPS
        self.total_frames = 0
        self.current_frame_number = 0

    def load_video(self, video) -> bool:
        """Load a video from a Video object.

        Args:
            video: Video object to load

        Returns:
            True if loaded successfully, False otherwise
        """
        # Cleanup previous video
        self.close()

        try:
            # Extract video from zip to temp file
            self.temp_video_path = self._extract_from_zip(
                video.zip_path, video.video_filename
            )

            # Open with OpenCV
            self.current_capture = cv2.VideoCapture(self.temp_video_path)
            if not self.current_capture.isOpened():
                return False

            # Get video properties
            self.fps = self.current_capture.get(cv2.CAP_PROP_FPS)
            self.total_frames = int(self.current_capture.get(cv2.CAP_PROP_FRAME_COUNT))
            self.current_frame_number = 0
            self.current_video = video

            return True

        except Exception as e:
            print(f"Error loading video: {e}")
            self.close()
            return False

    def get_frame(self, frame_number: int) -> Optional[np.ndarray]:
        """Get a specific frame.

        Args:
            frame_number: Frame number to retrieve (0-indexed)

        Returns:
            Frame as numpy array (BGR format), or None if error
        """
        if not self.current_capture:
            return None

        if frame_number < 0 or frame_number >= self.total_frames:
            return None

        # Seek to frame
        self.current_capture.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        self.current_frame_number = frame_number

        # Read frame
        ret, frame = self.current_capture.read()
        if not ret:
            return None

        return frame

    def get_frame_at_timestamp(self, timestamp: float) -> Optional[np.ndarray]:
        """Get frame at a specific timestamp.

        Args:
            timestamp: Timestamp in seconds

        Returns:
            Frame as numpy array, or None if error
        """
        frame_number = int(timestamp * self.fps)
        return self.get_frame(frame_number)

    def frame_to_timestamp(self, frame_number: int) -> float:
        """Convert frame number to timestamp.

        Args:
            frame_number: Frame number

        Returns:
            Timestamp in seconds
        """
        return frame_number / self.fps if self.fps > 0 else 0.0

    def timestamp_to_frame(self, timestamp: float) -> int:
        """Convert timestamp to frame number.

        Args:
            timestamp: Timestamp in seconds

        Returns:
            Frame number
        """
        return int(timestamp * self.fps)

    def get_current_frame(self) -> Optional[np.ndarray]:
        """Get current frame.

        Returns:
            Current frame as numpy array, or None if error
        """
        return self.get_frame(self.current_frame_number)

    def close(self):
        """Close current video and cleanup resources."""
        if self.current_capture:
            self.current_capture.release()
            self.current_capture = None

        # Clean up temp file
        if self.temp_video_path and Path(self.temp_video_path).exists():
            try:
                Path(self.temp_video_path).unlink()
            except Exception:
                pass
            self.temp_video_path = None

        self.current_video = None
        self.total_frames = 0
        self.current_frame_number = 0

    def _extract_from_zip(self, zip_path: str, filename: str) -> str:
        """Extract a file from zip to temporary location.

        Args:
            zip_path: Path to zip file
            filename: Filename within zip

        Returns:
            Path to extracted temporary file
        """
        with zipfile.ZipFile(zip_path, "r") as zf:
            # Use tempfile with same extension
            suffix = Path(filename).suffix
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=suffix, prefix="labelcoc_"
            ) as tmp:
                tmp_path = tmp.name

            # Extract to temp location
            with open(tmp_path, "wb") as f:
                f.write(zf.read(filename))

            return tmp_path

    def __del__(self):
        """Cleanup on deletion."""
        self.close()
