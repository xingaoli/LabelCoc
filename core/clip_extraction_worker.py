"""Background worker for extracting camera frames and egomotion data."""

import zipfile
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PySide6.QtCore import QObject, Signal

# Global 10Hz timeline: 0-20.1s, 201 frames
VIDEO_DURATION_SEC = 20.1
SAMPLE_RATE_HZ = 10.0
GLOBAL_TIMESTAMPS = np.arange(0, VIDEO_DURATION_SEC * 1_000_000, int(1_000_000 / SAMPLE_RATE_HZ)).astype(np.int64)
EXPECTED_MIN_FRAMES = 201


class ClipExtractionWorker(QObject):
    """Worker that extracts camera frames and egomotion in a background thread.

    Must be moved to a QThread before use.
    """

    extraction_progress = Signal(str, int)   # (message, percent)
    extraction_finished = Signal(bool, str)  # (success, message)
    extraction_error = Signal(str)           # error message

    def __init__(self, data_root: str, video_uuid: str, chunk_id: int,
                 cameras_to_extract: list, cache_root: str,
                 extract_egomotion: bool = True,
                 parent=None):
        super().__init__(parent)
        self.data_root = Path(data_root)
        self.video_uuid = video_uuid
        self.chunk_id = chunk_id
        self.cameras_to_extract = cameras_to_extract
        self.cache_root = Path(cache_root)
        self.extract_egomotion = extract_egomotion
        self._cancelled = False

    def cancel(self):
        """Request cancellation."""
        self._cancelled = True

    def run(self):
        """Execute extraction. Called from QThread."""
        try:
            import physical_ai_av

            self.extraction_progress.emit(f"Extracting clip {self.video_uuid[:8]}...", 0)

            # Check which cameras need extraction
            cameras_needed = []
            for cam in self.cameras_to_extract:
                frame_dir = self.cache_root / "samples" / cam / f"{cam}.chunk_{self.chunk_id:04d}" / self.video_uuid / "images"
                if frame_dir.exists() and len(list(frame_dir.glob("frame_*.jpg"))) >= EXPECTED_MIN_FRAMES:
                    continue  # Already cached
                cameras_needed.append(cam)

            if not cameras_needed and self._egomotion_cached():
                self.extraction_progress.emit("Using cached data", 100)
                self.extraction_finished.emit(True, "Loaded from cache")
                return

            # Initialize dataset interface
            avdi = physical_ai_av.OfflinePhysicalAIAVDatasetInterface(str(self.data_root))

            # Extract camera frames
            total_steps = len(cameras_needed) + (1 if self.extract_egomotion and not self._egomotion_cached() else 0)
            if total_steps == 0:
                total_steps = 1
            step = 0

            for camera_name in cameras_needed:
                if self._cancelled:
                    self.extraction_finished.emit(False, "Cancelled")
                    return

                step += 1
                percent = int(80 * step / total_steps)
                self.extraction_progress.emit(f"Extracting {camera_name}...", percent)
                self._extract_camera_frames(avdi, camera_name)

            # Extract corrected egomotion
            if self.extract_egomotion and not self._egomotion_cached():
                if self._cancelled:
                    self.extraction_finished.emit(False, "Cancelled")
                    return

                step += 1
                percent = int(80 * step / total_steps) + 15
                self.extraction_progress.emit("Extracting egomotion...", percent)
                self._extract_egomotion(avdi)

            self.extraction_progress.emit("Complete", 100)
            self.extraction_finished.emit(True, "Extraction complete")

        except Exception as e:
            self.extraction_error.emit(f"Extraction failed: {e}")

    def _extract_camera_frames(self, avdi, camera_name: str):
        """Extract frames for a single camera.

        Args:
            avdi: PhysicalAI dataset interface
            camera_name: Camera name
        """
        video_output_dir = (self.cache_root / "samples" / camera_name
                            / f"{camera_name}.chunk_{self.chunk_id:04d}"
                            / self.video_uuid)
        images_dir = video_output_dir / "images"
        anno_dir = video_output_dir / "anno"

        images_dir.mkdir(parents=True, exist_ok=True)
        anno_dir.mkdir(parents=True, exist_ok=True)

        # Get camera object
        attr_name = camera_name.upper()
        camera = avdi.get_clip_feature(self.video_uuid, getattr(avdi.features.CAMERA, attr_name))

        # Decode frames at global timestamps
        frames, actual_timestamps = camera.decode_images_from_timestamps(GLOBAL_TIMESTAMPS)

        # Save frames (RGB -> BGR for cv2.imwrite)
        for i, frame in enumerate(frames):
            if self._cancelled:
                return
            frame_filename = images_dir / f"frame_{i:06d}.jpg"
            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            cv2.imwrite(str(frame_filename), frame_bgr, [cv2.IMWRITE_JPEG_QUALITY, 50])

        # Save actual timestamps
        timestamps_df = pd.DataFrame({'timestamp': actual_timestamps})
        timestamps_df.index.name = 'frame_index'
        timestamps_df.to_parquet(anno_dir / "timestamps.parquet")

    def _extract_egomotion(self, avdi):
        """Extract and save corrected egomotion for this clip.

        Args:
            avdi: PhysicalAI dataset interface
        """
        egomotion_output_dir = self.cache_root / "labels" / "egomotion_corrected"
        egomotion_output_dir.mkdir(parents=True, exist_ok=True)

        # Load egomotion data
        egomotion = avdi.get_clip_feature(
            self.video_uuid,
            avdi.features.LABELS.EGOMOTION,
            maybe_stream=False
        )

        # Interpolate at global timestamps
        ego_data = egomotion(GLOBAL_TIMESTAMPS)

        # Extract components
        translations = ego_data.pose.translation
        rotations = ego_data.pose.rotation.as_quat()
        velocities = ego_data.velocity
        accelerations = ego_data.acceleration
        curvatures = ego_data.curvature

        # Build dataframe
        data = {
            'timestamp': GLOBAL_TIMESTAMPS,
            'qx': rotations[:, 0], 'qy': rotations[:, 1],
            'qz': rotations[:, 2], 'qw': rotations[:, 3],
            'x': translations[:, 0], 'y': translations[:, 1], 'z': translations[:, 2],
            'vx': velocities[:, 0], 'vy': velocities[:, 1], 'vz': velocities[:, 2],
            'ax': accelerations[:, 0], 'ay': accelerations[:, 1], 'az': accelerations[:, 2],
            'curvature': curvatures.flatten(),
        }
        df = pd.DataFrame(data)

        # Save as parquet in a temp dir, then add to the chunk zip
        temp_dir = egomotion_output_dir / f".temp_{self.video_uuid}"
        temp_dir.mkdir(parents=True, exist_ok=True)
        parquet_path = temp_dir / f"{self.video_uuid}.egomotion.parquet"
        df.to_parquet(parquet_path, index=False)

        # Add to chunk zip (create if not exists, or update)
        zip_path = egomotion_output_dir / f"egomotion.chunk_{self.chunk_id:04d}.zip"

        # Read existing zip entries if zip exists
        existing_entries = {}
        if zip_path.exists():
            with zipfile.ZipFile(zip_path, 'r') as zf:
                for name in zf.namelist():
                    if name != f"{self.video_uuid}.egomotion.parquet":
                        existing_entries[name] = zf.read(name)

        # Write updated zip
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for name, data_bytes in existing_entries.items():
                zf.writestr(name, data_bytes)
            zf.write(parquet_path, arcname=parquet_path.name)

        # Cleanup temp
        parquet_path.unlink()
        temp_dir.rmdir()

    def _egomotion_cached(self) -> bool:
        """Check if egomotion for this clip is already cached."""
        zip_path = self.cache_root / "labels" / "egomotion_corrected" / f"egomotion.chunk_{self.chunk_id:04d}.zip"
        if not zip_path.exists():
            return False
        target = f"{self.video_uuid}.egomotion.parquet"
        with zipfile.ZipFile(zip_path, 'r') as zf:
            return target in zf.namelist()
