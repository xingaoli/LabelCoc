"""Egomotion data manager for vehicle telemetry."""

import io
import zipfile
from pathlib import Path
from typing import Optional

import pandas as pd
import numpy as np


class EgomotionManager:
    """Manages egomotion (vehicle telemetry) data loading and lookup.

    The corrected egomotion data is time-aligned with camera frames at 10Hz.
    No interpolation is needed - direct frame indexing can be used.
    """

    def __init__(self, dataset_path: str, egomotion_dir_override: str = ""):
        """Initialize egomotion manager.

        Args:
            dataset_path: Path to dataset root directory
            egomotion_dir_override: Override path for egomotion_corrected directory.
                If provided, used instead of dataset_path/labels/egomotion_corrected.
        """
        self.dataset_path = Path(dataset_path)
        if egomotion_dir_override:
            self.egomotion_dir = Path(egomotion_dir_override)
        else:
            self.egomotion_dir = self.dataset_path / "labels" / "egomotion_corrected"
        self.current_data = None
        self.current_uuid = None

    def load_egomotion(self, video_uuid: str) -> bool:
        """Load egomotion data for a video.

        Args:
            video_uuid: UUID of the video

        Returns:
            True if loaded successfully
        """
        # Find the chunk file that contains this UUID
        if not self.egomotion_dir.exists():
            print(f"Egomotion directory not found: {self.egomotion_dir}")
            return False

        # Search through all zip files
        for zip_path in self.egomotion_dir.glob("*.zip"):
            try:
                with zipfile.ZipFile(zip_path, 'r') as zf:
                    # Look for the egomotion file
                    egomotion_filename = f"{video_uuid}.egomotion.parquet"
                    if egomotion_filename in zf.namelist():
                        # Read parquet data
                        data = zf.read(egomotion_filename)
                        self.current_data = pd.read_parquet(io.BytesIO(data), engine='pyarrow')
                        self.current_uuid = video_uuid
                        return True
            except Exception as e:
                print(f"Error loading egomotion from {zip_path}: {e}")
                continue

        return False

    def get_data_at_frame(self, frame_number: int) -> Optional[dict]:
        """Get egomotion data for a specific frame.

        Since corrected egomotion is time-aligned with camera frames (10Hz),
        we can directly index into the data.

        Args:
            frame_number: Frame number (0-indexed)

        Returns:
            Dictionary with egomotion data, or None if not available
        """
        if self.current_data is None:
            return None

        # Direct index access since data is time-aligned
        if frame_number < 0 or frame_number >= len(self.current_data):
            return None

        row = self.current_data.iloc[frame_number]

        return {
            'timestamp': row['timestamp'],
            'qx': row['qx'],
            'qy': row['qy'],
            'qz': row['qz'],
            'qw': row['qw'],
            'x': row['x'],
            'y': row['y'],
            'z': row['z'],
            'vx': row.get('vx', 0.0),
            'vy': row.get('vy', 0.0),
            'vz': row.get('vz', 0.0),
            'ax': row.get('ax', 0.0),
            'ay': row.get('ay', 0.0),
            'az': row.get('az', 0.0),
            'curvature': row.get('curvature', 0.0),
        }

    def is_loaded(self) -> bool:
        """Check if egomotion data is loaded.

        Returns:
            True if data is loaded
        """
        return self.current_data is not None

    def get_frame_count(self) -> int:
        """Get number of frames in egomotion data.

        Returns:
            Number of data rows
        """
        if self.current_data is None:
            return 0
        return len(self.current_data)

    def get_all_data(self) -> Optional[pd.DataFrame]:
        """Get all egomotion data.

        Returns:
            DataFrame with all egomotion data, or None if not loaded
        """
        return self.current_data
