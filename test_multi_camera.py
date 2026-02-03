"""Test multi-camera player and vehicle data panel."""

import sys
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QSplitter

from core.dataset_scanner import DatasetScanner
from core.egomotion_manager import EgomotionManager
from core.video_manager import VideoManager
from models.video import Video
from ui.widgets.multi_camera_player import MultiCameraPlayer
from ui.widgets.vehicle_data_panel import VehicleDataPanel


class TestMultiCameraWindow(QMainWindow):
    """Test window for multi-camera view."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Multi-Camera Test")
        self.setMinimumSize(1400, 900)

        # Managers
        self.scanner = None
        self.video_managers = {}  # camera_name -> VideoManager
        self.egomotion_manager = None

        self._init_ui()
        self._load_data()

    def _init_ui(self):
        """Initialize UI."""
        central = QWidget()
        layout = QVBoxLayout()
        central.setLayout(layout)
        self.setCentralWidget(central)

        # Multi-camera player
        self.multi_player = MultiCameraPlayer()
        self.multi_player.frame_changed.connect(self._on_frame_changed)
        layout.addWidget(self.multi_player)

        # Vehicle data panel
        self.vehicle_panel = VehicleDataPanel()
        layout.addWidget(self.vehicle_panel)

    def _load_data(self):
        """Load dataset and videos."""
        dataset_path = "data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar"

        # Scan dataset
        print("Scanning dataset...")
        self.scanner = DatasetScanner(dataset_path)
        videos = self.scanner.scan_all()
        print(f"Found {len(videos)} videos")

        # Group videos by camera
        from collections import defaultdict
        videos_by_camera = defaultdict(list)
        for video in videos:
            videos_by_camera[video.camera_name].append(video)

        # Create video managers for each camera
        print("Loading video managers...")
        for camera_name in videos_by_camera.keys():
            if camera_name.startswith('.'):
                continue
            vm = VideoManager()
            self.video_managers[camera_name] = vm
            print(f"  - {camera_name}: {len(videos_by_camera[camera_name])} videos")

        # Set video managers to player
        self.multi_player.set_video_managers(self.video_managers)

        # Load egomotion manager
        print("Loading egomotion manager...")
        self.egomotion_manager = EgomotionManager(dataset_path)

        # Load a sample video (use first video)
        if videos:
            sample_video = videos[0]
            print(f"\nLoading video: {sample_video.uuid[:8]}")

            # Load all cameras for this UUID
            for camera_name, vm in self.video_managers.items():
                # Find video for this camera with same UUID
                camera_videos = [v for v in videos_by_camera[camera_name]
                                if v.uuid == sample_video.uuid]
                if camera_videos:
                    vm.load_video(camera_videos[0])
                    print(f"  ✓ Loaded {camera_name}")

            # Load egomotion
            if self.egomotion_manager.load_egomotion(sample_video.uuid):
                print(f"  ✓ Loaded egomotion data")

            # Load videos in player
            self.multi_player.load_videos(sample_video.uuid)

            # Update vehicle data for frame 0
            self._update_vehicle_data(0)

    def _on_frame_changed(self, frame_number: int):
        """Handle frame change."""
        self._update_vehicle_data(frame_number)

    def _update_vehicle_data(self, frame_number: int):
        """Update vehicle data display."""
        fps = self.multi_player.fps
        data = self.egomotion_manager.get_data_at_frame(frame_number, fps)
        if data:
            self.vehicle_panel.update_data(data)


def main():
    app = QApplication(sys.argv)

    window = TestMultiCameraWindow()
    window.show()

    # Auto-close after 5 seconds
    QTimer.singleShot(5000, app.quit)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
