"""Egomotion data manager for vehicle telemetry."""

import io
import zipfile
from pathlib import Path
from typing import Optional

import pandas as pd
import numpy as np


class EgomotionManager:
    """Manages egomotion (vehicle telemetry) data loading and lookup."""

    def __init__(self, dataset_path: str):
        """Initialize egomotion manager.

        Args:
            dataset_path: Path to dataset root directory
        """
        self.dataset_path = Path(dataset_path)
        self.egomotion_dir = self.dataset_path / "labels" / "egomotion"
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

    def get_data_at_frame(self, frame_number: int, fps: float = 30.0) -> Optional[dict]:
        """Get egomotion data for a specific frame.

        Args:
            frame_number: Frame number
            fps: Frame rate (for timestamp calculation)

        Returns:
            Dictionary with egomotion data, or None if not available
        """
        if self.current_data is None:
            return None

        # Calculate timestamp in microseconds
        # Note: egomotion timestamps seem to be in microseconds
        timestamp_us = int((frame_number / fps) * 1_000_000)

        # Find closest row
        # The egomotion data might not align exactly, so find nearest
        if len(self.current_data) == 0:
            return None

        # Find index of closest timestamp
        idx = (self.current_data['timestamp'] - timestamp_us).abs().idxmin()
        row = self.current_data.iloc[idx]

        return {
            'timestamp': row['timestamp'],
            'qx': row['qx'],
            'qy': row['qy'],
            'qz': row['qz'],
            'qw': row['qw'],
            'x': row['x'],
            'y': row['y'],
            'z': row['z'],
            'vx': row['vx'],
            'vy': row['vy'],
            'vz': row['vz'],
            'ax': row['ax'],
            'ay': row['ay'],
            'az': row['az'],
            'curvature': row['curvature'],
        }

    def get_data_at_timestamp(self, timestamp_us: int) -> Optional[dict]:
        """Get egomotion data at a specific timestamp.

        Args:
            timestamp_us: Timestamp in microseconds

        Returns:
            Dictionary with egomotion data, or None
        """
        if self.current_data is None:
            return None

        idx = (self.current_data['timestamp'] - timestamp_us).abs().idxmin()
        row = self.current_data.iloc[idx]

        return {
            'timestamp': row['timestamp'],
            'qx': row['qx'],
            'qy': row['qy'],
            'qz': row['qz'],
            'qw': row['qw'],
            'x': row['x'],
            'y': row['y'],
            'z': row['z'],
            'vx': row['vx'],
            'vy': row['vy'],
            'vz': row['vz'],
            'ax': row['ax'],
            'ay': row['ay'],
            'az': row['az'],
            'curvature': row['curvature'],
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
