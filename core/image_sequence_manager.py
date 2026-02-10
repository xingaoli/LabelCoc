"""Image sequence manager for loading and managing image frames."""

from pathlib import Path
from typing import Optional

import cv2
import numpy as np


class ImageSequenceManager:
    """Manages image sequence loading and frame extraction."""

    def __init__(self):
        """Initialize image sequence manager."""
        self.current_video = None
        self.frame_dir = None
        self.frame_files = []
        self.fps = 10.0  # 10Hz extracted frames
        self.total_frames = 0
        self.current_frame_number = 0

    def load_video(self, video) -> bool:
        """Load an image sequence from a Video object.

        Args:
            video: Video object to load

        Returns:
            True if loaded successfully, False otherwise
        """
        # Cleanup previous video
        self.close()

        try:
            self.frame_dir = Path(video.frame_dir)

            if not self.frame_dir.exists():
                print(f"Frame directory does not exist: {self.frame_dir}")
                return False

            # Get all frame files sorted by name
            # Frame files are named frame_XXXXXX.jpg
            self.frame_files = sorted(
                [f for f in self.frame_dir.glob("frame_*.jpg")],
                key=lambda x: x.stem
            )

            if not self.frame_files:
                print(f"No frame files found in {self.frame_dir}")
                return False

            self.total_frames = len(self.frame_files)
            self.current_frame_number = 0
            self.current_video = video

            return True

        except Exception as e:
            print(f"Error loading image sequence: {e}")
            self.close()
            return False

    def get_frame(self, frame_number: int) -> Optional[np.ndarray]:
        """Get a specific frame.

        Args:
            frame_number: Frame number to retrieve (0-indexed)

        Returns:
            Frame as numpy array (BGR format), or None if error
        """
        if frame_number < 0 or frame_number >= self.total_frames:
            return None

        try:
            frame_path = self.frame_files[frame_number]
            frame = cv2.imread(str(frame_path))

            if frame is None:
                print(f"Failed to read frame: {frame_path}")
                return None

            self.current_frame_number = frame_number
            return frame

        except Exception as e:
            print(f"Error reading frame {frame_number}: {e}")
            return None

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
        self.current_video = None
        self.frame_dir = None
        self.frame_files = []
        self.total_frames = 0
        self.current_frame_number = 0

    def __del__(self):
        """Cleanup on deletion."""
        self.close()
