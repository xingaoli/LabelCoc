"""Main application window."""

from pathlib import Path

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from core.annotation_manager import AnnotationManager
from core.dataset_scanner import DatasetScanner
from core.egomotion_manager import EgomotionManager
from core.image_sequence_manager import ImageSequenceManager
from core.meta_action_manager import MetaActionManager
from models.annotation import Annotation, MetaActionKeyframe
from models.video import Video
from ui.widgets.annotation_panel import AnnotationPanel, AnnotationType
from ui.widgets.multi_camera_player import MultiCameraPlayer
from ui.widgets.vehicle_data_panel import VehicleDataPanel
from ui.widgets.video_list import VideoList


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        """Initialize main window."""
        super().__init__()

        # Managers
        self.video_managers = {}  # camera_name -> ImageSequenceManager
        self.annotation_manager = AnnotationManager()
        self.meta_action_manager = MetaActionManager()
        self.egomotion_manager = None
        self.dataset_scanner = None

        # Current video
        self.current_video: Video = None
        self.current_video_uuid: str = None
        self.all_videos_by_camera = {}  # Store all videos grouped by camera for current UUID
        self.current_annotation_type = AnnotationType.META_ACTION  # Current annotation type (default: meta-action)

        self._init_ui()
        self._create_menus()
        self._create_status_bar()

        # Load dataset by default
        self._load_default_dataset()

    def _init_ui(self):
        """Initialize UI components."""
        self.setWindowTitle("LabelCoc - Video Annotation Tool")
        self.setMinimumSize(1600, 1000)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)

        # Main layout
        main_layout = QHBoxLayout()
        central.setLayout(main_layout)

        # Main horizontal splitter
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left/Center panel: Multi-camera player (takes most space)
        center_panel = QWidget()
        center_layout = QVBoxLayout()

        # Multi-camera player
        center_layout.addWidget(QLabel("<b>Multi-Camera View</b>"))
        self.multi_camera_player = MultiCameraPlayer()
        self.multi_camera_player.frame_changed.connect(self._on_frame_changed)
        self.multi_camera_player.layout_changed.connect(self._on_layout_changed)
        center_layout.addWidget(self.multi_camera_player)

        center_panel.setLayout(center_layout)

        # Right panel: Vertical splitter with Annotations, Vehicle Data, Video List
        right_splitter = QSplitter(Qt.Orientation.Vertical)

        # Annotations panel (top right)
        annotations_panel = QWidget()
        annotations_layout = QVBoxLayout()
        self.annotation_panel = AnnotationPanel()
        self.annotation_panel.annotation_added.connect(self._on_annotation_added)
        self.annotation_panel.annotation_removed.connect(self._on_annotation_removed)
        self.annotation_panel.jump_to_frame.connect(self._on_jump_to_frame)
        self.annotation_panel.annotation_type_changed.connect(self._on_annotation_type_changed)
        self.annotation_panel.meta_action_add_keyframe.connect(self._on_meta_action_add_keyframe)
        self.annotation_panel.meta_action_remove_keyframe.connect(self._on_meta_action_remove_keyframe)
        annotations_layout.addWidget(self.annotation_panel)
        annotations_panel.setLayout(annotations_layout)

        # Vehicle data panel (middle right)
        self.vehicle_data_panel = VehicleDataPanel()

        # Video list panel (bottom right)
        video_list_panel = QWidget()
        video_list_layout = QVBoxLayout()
        video_list_layout.addWidget(QLabel("<b>Videos</b>"))
        self.video_list = VideoList()
        self.video_list.video_selected.connect(self._on_video_selected)
        video_list_layout.addWidget(self.video_list)
        video_list_panel.setLayout(video_list_layout)

        # Add right panels to vertical splitter
        right_splitter.addWidget(annotations_panel)
        right_splitter.addWidget(self.vehicle_data_panel)
        right_splitter.addWidget(video_list_panel)

        # Add panels to main splitter
        main_splitter.addWidget(center_panel)
        main_splitter.addWidget(right_splitter)

        # Set initial sizes (75% for video, 25% for right panel)
        main_splitter.setSizes([1200, 400])
        # Set right panel vertical sizes (30% annotations, 20% vehicle data, 50% video list)
        right_splitter.setSizes([150, 100, 250])

        main_layout.addWidget(main_splitter)

    def _create_menus(self):
        """Create menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        # Open dataset action
        open_dataset_action = QAction("&Open Dataset...", self)
        open_dataset_action.setShortcut("Ctrl+O")
        open_dataset_action.triggered.connect(self._open_dataset)
        file_menu.addAction(open_dataset_action)

        # Save annotations action
        save_action = QAction("&Save Annotations", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._save_annotations)
        file_menu.addAction(save_action)

        file_menu.addSeparator()

        # Exit action
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Help menu
        help_menu = menubar.addMenu("&Help")

        # About action
        about_action = QAction("&About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _create_status_bar(self):
        """Create status bar."""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def _load_default_dataset(self):
        """Load default dataset from data directory."""
        default_path = Path("data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar")
        if default_path.exists():
            self._load_dataset(str(default_path))
        else:
            self.status_bar.showMessage("Default dataset not found. Please open dataset manually.")

    def _load_dataset(self, dataset_path: str):
        """Load dataset from path.

        Args:
            dataset_path: Path to dataset directory
        """
        try:
            self.dataset_scanner = DatasetScanner(dataset_path)

            # Scan all videos
            videos = self.dataset_scanner.scan_all()

            if not videos:
                QMessageBox.warning(self, "No Videos", "No videos found in the dataset.")
                return

            # Group videos by camera
            from collections import defaultdict
            videos_by_camera = defaultdict(list)
            for video in videos:
                videos_by_camera[video.camera_name].append(video)

            # Create video managers for each camera
            for camera_name in videos_by_camera.keys():
                if not camera_name.startswith('.'):
                    vm = ImageSequenceManager()
                    self.video_managers[camera_name] = vm

            # Set video managers to player
            self.multi_camera_player.set_video_managers(self.video_managers)

            # Load videos in list
            self.video_list.load_videos(videos)

            # Create egomotion manager (for trajectory projection and other features)
            self.egomotion_manager = EgomotionManager(dataset_path)

            self.status_bar.showMessage(f"Loaded {len(videos)} videos from {len(self.video_managers)} cameras")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load dataset:\n{e}")

    @Slot(object)
    def _open_dataset(self):
        """Handle open dataset menu action."""
        directory = QFileDialog.getExistingDirectory(self, "Select Dataset Directory")
        if directory:
            self._load_dataset(directory)

    @Slot(object)
    def _on_video_selected(self, video: Video):
        """Handle video selection.

        Args:
            video: Selected Video object
        """
        self.current_video = video
        self.current_video_uuid = video.uuid

        # Group all videos by camera for this UUID
        from collections import defaultdict
        if self.dataset_scanner:
            all_videos = self.dataset_scanner.scan_all()
            videos_by_camera = defaultdict(list)
            for v in all_videos:
                if v.uuid == video.uuid:
                    videos_by_camera[v.camera_name].append(v)

            # Store for later use when layout changes
            self.all_videos_by_camera = dict(videos_by_camera)

            # Load videos only for cameras in current layout
            self._load_videos_for_current_layout()

            # Load egomotion data for trajectory projection and other features
            if self.egomotion_manager:
                self.egomotion_manager.load_egomotion(video.uuid)

            # Load meta-action data and extract smooth_data for vehicle panel
            if self.meta_action_manager.load(video.uuid):
                # Load smooth_data into vehicle panel for real-time display
                smooth_data = self.meta_action_manager.current_data.smooth_data
                if smooth_data:
                    self.vehicle_data_panel.load_data(smooth_data)
                else:
                    # Fallback to egomotion data if smooth_data not available
                    all_data = self.egomotion_manager.get_all_data() if self.egomotion_manager else None
                    if all_data is not None:
                        self.vehicle_data_panel.load_data(all_data)
                    else:
                        self.vehicle_data_panel.clear_data()

                # Load keyframes into annotation panel
                self.annotation_panel.load_keyframes(self.meta_action_manager.get_all_keyframes())
                # If currently in meta-action mode, update the UI for current frame
                if self.current_annotation_type == AnnotationType.META_ACTION:
                    self._update_meta_action_ui_for_current_frame()
            else:
                # No meta-action data, use egomotion for vehicle panel
                all_data = self.egomotion_manager.get_all_data() if self.egomotion_manager else None
                if all_data is not None:
                    self.vehicle_data_panel.load_data(all_data)
                else:
                    self.vehicle_data_panel.clear_data()
                self.annotation_panel.clear_keyframes()

            # Load videos in player (pass clip_id for trajectory projection)
            self.multi_camera_player.load_videos(video.uuid, clip_id=video.uuid)

            # Load or create annotation file
            if self.annotation_manager.annotation_exists(video):
                self.annotation_manager.load(video)
            else:
                self.annotation_manager.create_new(video)

            # Load annotations into panel
            self.annotation_panel.load_annotations(self.annotation_manager.get_all_annotations())

            self.status_bar.showMessage(f"Loaded: {video.camera_name} - {video.uuid[:8]}")

    def _load_videos_for_current_layout(self):
        """Load videos only for cameras in the current layout."""
        from ui.widgets.multi_camera_player import MultiCameraPlayer

        # Get current layout's active cameras
        layout_name = self.multi_camera_player.layout_combo.currentText()
        active_cameras = MultiCameraPlayer.CAMERA_LAYOUTS.get(layout_name, [])

        # Close all video managers first to free resources
        for camera_name, vm in self.video_managers.items():
            vm.close()

        # Load only videos for active cameras
        loaded_count = 0
        for camera_name in active_cameras:
            if camera_name in self.video_managers:
                camera_videos = self.all_videos_by_camera.get(camera_name, [])
                if camera_videos:
                    if self.video_managers[camera_name].load_video(camera_videos[0]):
                        loaded_count += 1

        return loaded_count

    @Slot(list)
    def _on_layout_changed(self, active_cameras: list):
        """Handle layout change in multi-camera player.

        Args:
            active_cameras: List of camera names that should be loaded
        """
        if not self.current_video_uuid:
            return

        # Close all video managers to free resources
        for camera_name, vm in self.video_managers.items():
            vm.close()

        # Load only videos for active cameras
        loaded_count = 0
        for camera_name in active_cameras:
            if camera_name in self.video_managers:
                camera_videos = self.all_videos_by_camera.get(camera_name, [])
                if camera_videos:
                    if self.video_managers[camera_name].load_video(camera_videos[0]):
                        loaded_count += 1

        # Update player display (pass clip_id for trajectory projection)
        self.multi_camera_player.load_videos(self.current_video_uuid, clip_id=self.current_video_uuid)

        self.status_bar.showMessage(f"Layout changed: Loaded {loaded_count} cameras")

    @Slot(int)
    def _on_frame_changed(self, frame_number: int):
        """Handle frame change in video player.

        Args:
            frame_number: New frame number
        """
        timestamp = self.multi_camera_player.get_current_timestamp()
        self.annotation_panel.set_current_frame(frame_number, timestamp)

        # Update vehicle data display to current frame
        self.vehicle_data_panel.set_frame(frame_number)

        # If in meta-action mode, also update vehicle data for annotation panel
        if self.current_annotation_type == AnnotationType.META_ACTION:
            self._update_meta_action_ui_for_current_frame()

    def _update_meta_action_ui_for_current_frame(self):
        """Update meta-action UI for the current frame."""
        frame_number = self.multi_camera_player.get_current_frame_number()

        if self.meta_action_manager.is_loaded():
            # Get raw data from smooth_data in meta-action file
            raw_data = self.meta_action_manager.get_raw_data_at_frame(frame_number)
            if raw_data:
                speed = raw_data['speed']
                acceleration = raw_data['acceleration']
                yaw_rate = raw_data['yaw_rate']
                long_action = raw_data['long_action']
                lat_action = raw_data['lat_action']

                self.annotation_panel.set_vehicle_data(
                    speed, acceleration, yaw_rate, long_action, lat_action
                )

    @Slot(int, float, str)
    def _on_annotation_added(self, frame_number: int, timestamp: float, text: str):
        """Handle annotation addition.

        Args:
            frame_number: Frame number
            timestamp: Timestamp in seconds
            text: Annotation text
        """
        self.annotation_manager.add_annotation(frame_number, timestamp, text)
        self.annotation_panel.load_annotations(self.annotation_manager.get_all_annotations())
        self._save_annotations()
        self.status_bar.showMessage(f"Added annotation at frame {frame_number}")

    @Slot(int)
    def _on_annotation_removed(self, frame_number: int):
        """Handle annotation removal.

        Args:
            frame_number: Frame number
        """
        if self.annotation_manager.remove_annotation(frame_number):
            self.annotation_panel.load_annotations(self.annotation_manager.get_all_annotations())
            self._save_annotations()
            self.status_bar.showMessage(f"Removed annotation at frame {frame_number}")

    @Slot(int)
    def _on_jump_to_frame(self, frame_number: int):
        """Handle jump to frame request.

        Args:
            frame_number: Frame number to jump to
        """
        self.multi_camera_player.go_to_frame(frame_number)

    @Slot()
    def _save_annotations(self):
        """Save annotations to file."""
        if self.annotation_manager.save():
            self.status_bar.showMessage("Annotations saved")
        else:
            self.status_bar.showMessage("Failed to save annotations")

    @Slot(str)
    def _on_annotation_type_changed(self, annotation_type: str):
        """Handle annotation type change.

        Args:
            annotation_type: New annotation type ("CoC" or "Meta-action")
        """
        if annotation_type == "CoC":
            self.current_annotation_type = AnnotationType.COC
        else:
            self.current_annotation_type = AnnotationType.META_ACTION
            # Load meta-action data if not already loaded
            if self.current_video_uuid and not self.meta_action_manager.is_loaded():
                if self.meta_action_manager.load(self.current_video_uuid):
                    self.annotation_panel.load_keyframes(self.meta_action_manager.get_all_keyframes())

    @Slot(int, int, float, float, float, str, str)
    def _on_meta_action_add_keyframe(self, frame_index: int, timestamp_us: int, speed: float,
                                     acceleration: float, yaw_rate: float, long_action: str, lat_action: str):
        """Handle meta-action keyframe addition.

        Args:
            frame_index: Frame index
            timestamp_us: Timestamp in microseconds
            speed: Speed in m/s
            acceleration: Acceleration in m/s²
            yaw_rate: Yaw rate in rad/s
            long_action: Longitudinal action label
            lat_action: Lateral action label
        """
        if not self.meta_action_manager.is_loaded():
            return

        self.meta_action_manager.add_keyframe(
            frame_index, timestamp_us, speed, acceleration, yaw_rate,
            long_action, lat_action
        )
        self.meta_action_manager.save()
        self.annotation_panel.load_keyframes(self.meta_action_manager.get_all_keyframes())
        self.status_bar.showMessage(f"Added keyframe at frame {frame_index}")

    @Slot(int)
    def _on_meta_action_remove_keyframe(self, frame_index: int):
        """Handle meta-action keyframe removal.

        Args:
            frame_index: Frame index
        """
        if not self.meta_action_manager.is_loaded():
            return

        if self.meta_action_manager.remove_keyframe(frame_index):
            self.meta_action_manager.save()
            self.annotation_panel.load_keyframes(self.meta_action_manager.get_all_keyframes())
            self.status_bar.showMessage(f"Removed keyframe at frame {frame_index}")

    @Slot()
    def _show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "About LabelCoc",
            "<b>LabelCoc</b><br><br>"
            "Multi-Camera Video Annotation Tool for Autonomous Driving Dataset<br><br>"
            "Features:<br>"
            "• 6-camera synchronized view<br>"
            "• Real-time vehicle telemetry<br>"
            "• Frame-by-frame annotation<br>"
            "• Automatic playback<br><br>"
            "Built with PySide6 and OpenCV",
        )

    def closeEvent(self, event):
        """Handle window close event.

        Args:
            event: Close event
        """
        # Cleanup
        for vm in self.video_managers.values():
            vm.close()
        event.accept()
