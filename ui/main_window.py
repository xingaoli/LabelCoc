"""Main application window."""

import os
from collections import defaultdict
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Slot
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
from core.dataset_scanner import DatasetScanner, CACHE_ROOT
from core.egomotion_manager import EgomotionManager
from core.image_sequence_manager import ImageSequenceManager
from core.meta_action_manager import MetaActionManager
from core.clip_extraction_worker import ClipExtractionWorker
from models.annotation import Annotation, MetaActionKeyframe
from models.video import Video
from ui.widgets.annotation_panel import AnnotationPanel, AnnotationType
from ui.widgets.extraction_dialog import ExtractionDialog
from ui.widgets.multi_camera_player import MultiCameraPlayer
from ui.widgets.vehicle_data_panel import VehicleDataPanel
from ui.widgets.video_list import VideoList

# All cameras used by the UI layouts
ALL_UI_CAMERAS = [
    "camera_cross_left_120fov",
    "camera_front_wide_120fov",
    "camera_cross_right_120fov",
    "camera_rear_left_70fov",
    "camera_rear_tele_30fov",
    "camera_rear_right_70fov",
    "camera_front_tele_30fov",
]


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

        # Dataset paths
        self.data_root = None
        self.cache_root = CACHE_ROOT

        # Current video
        self.current_video: Video = None
        self.current_video_uuid: str = None
        self.all_videos_by_camera = {}  # Store all videos grouped by camera for current UUID
        self.current_annotation_type = AnnotationType.META_ACTION  # Current annotation type (default: meta-action)

        # Extraction state
        self._extraction_thread = None
        self._extraction_worker = None
        self._extraction_dialog = None
        self._extraction_is_initial_load = True  # True = first load, False = layout switch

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
        """Load default dataset from .env DATA_ROOT."""
        from dotenv import load_dotenv
        load_dotenv()

        data_root = os.getenv("DATA_ROOT", "")
        if data_root and Path(data_root).exists():
            self._load_dataset(data_root)
        else:
            self.status_bar.showMessage("DATA_ROOT not set or invalid. Please open dataset manually (Ctrl+O).")

    def _load_dataset(self, dataset_path: str):
        """Load dataset from path.

        Args:
            dataset_path: Path to raw dataset directory
        """
        try:
            self.data_root = Path(dataset_path)
            self.cache_root = CACHE_ROOT
            self.cache_root.mkdir(parents=True, exist_ok=True)

            self.dataset_scanner = DatasetScanner(dataset_path, cache_root=str(self.cache_root))

            # Scan all clips
            videos = self.dataset_scanner.scan_all()

            if not videos:
                QMessageBox.warning(self, "No Clips", "No clips found in the dataset.")
                return

            # Create video managers for all known cameras
            for camera_name in ALL_UI_CAMERAS:
                self.video_managers[camera_name] = ImageSequenceManager()

            # Set video managers to player
            self.multi_camera_player.set_video_managers(self.video_managers)

            # Set egomotion dir override on player (for trajectory projection)
            cache_egomotion_dir = self.cache_root / "labels" / "egomotion_corrected"
            self.multi_camera_player.egomotion_dir_override = str(cache_egomotion_dir)

            # Load videos in list
            self.video_list.load_videos(videos)

            # Create egomotion manager pointing to cache (extracted data)
            self.egomotion_manager = EgomotionManager(
                dataset_path, egomotion_dir_override=str(cache_egomotion_dir)
            )

            # Create annotation and meta-action managers pointing to original dataset labels
            # (annotations are NOT extracted, they remain in the original dataset)
            original_labels_dir = self.data_root / "labels"
            self.annotation_manager = AnnotationManager(labels_dir=str(original_labels_dir / "coc"))
            self.meta_action_manager = MetaActionManager(labels_dir=str(original_labels_dir))

            available_chunks = self.dataset_scanner.get_available_chunks()
            self.status_bar.showMessage(
                f"Loaded {len(videos)} clips from {len(available_chunks)} chunks"
            )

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
        """Handle video selection from the list.

        Checks cache, triggers extraction if needed, then loads clip data.

        Args:
            video: Selected Video object
        """
        self.current_video = video
        self.current_video_uuid = video.uuid

        # Check if primary camera frames are already cached
        if self.dataset_scanner.is_clip_cached(video.uuid, video.chunk_id):
            self._load_clip_data(video)
        else:
            self._extraction_is_initial_load = True
            self._start_extraction(video)

    def _start_extraction(self, video: Video, cameras: list = None):
        """Start background extraction for a clip.

        Args:
            video: Video object to extract
            cameras: List of camera names to extract. Defaults to all UI cameras.
        """
        if cameras is None:
            # Default: extract all cameras (wide + tele + others)
            cameras = list(ALL_UI_CAMERAS)

        # Create extraction worker
        self._extraction_worker = ClipExtractionWorker(
            data_root=str(self.data_root),
            video_uuid=video.uuid,
            chunk_id=video.chunk_id,
            cameras_to_extract=cameras,
            cache_root=str(self.cache_root),
        )

        # Create thread
        self._extraction_thread = QThread(self)
        self._extraction_worker.moveToThread(self._extraction_thread)
        self._extraction_thread.started.connect(self._extraction_worker.run)
        self._extraction_thread.finished.connect(self._extraction_thread.deleteLater)

        # Create dialog
        self._extraction_dialog = ExtractionDialog(self)

        # Connect signals
        self._extraction_worker.extraction_progress.connect(self._extraction_dialog.update_progress)
        self._extraction_worker.extraction_finished.connect(self._on_extraction_finished)
        self._extraction_worker.extraction_error.connect(self._on_extraction_error)
        self._extraction_dialog.rejected.connect(self._on_extraction_cancelled)

        # Disable video list during extraction
        self.video_list.setEnabled(False)

        # Start
        self._extraction_thread.start()
        self._extraction_dialog.show()

    @Slot(bool, str)
    def _on_extraction_finished(self, success: bool, message: str):
        """Handle extraction completion.

        Args:
            success: Whether extraction succeeded
            message: Status message
        """
        # Close dialog first before cleanup (cleanup sets dialog to None)
        if self._extraction_dialog:
            self._extraction_dialog.close()
            self._extraction_dialog = None

        self._cleanup_extraction()
        self.video_list.setEnabled(True)

        if success:
            if self.current_video:
                if self._extraction_is_initial_load:
                    self._load_clip_data(self.current_video)
                else:
                    current_layout = self.multi_camera_player.layout_combo.currentText()
                    active_cameras = MultiCameraPlayer.CAMERA_LAYOUTS[current_layout]
                    self._do_layout_change(active_cameras)
        else:
            QMessageBox.warning(self, "Extraction Failed", message)

    @Slot(str)
    def _on_extraction_error(self, message: str):
        """Handle extraction error.

        Args:
            message: Error message
        """
        # Save dialog ref before cleanup (cleanup sets it to None)
        dialog = self._extraction_dialog
        self._cleanup_extraction()
        self.video_list.setEnabled(True)

        if dialog:
            dialog.show_error(message)

        # If this was a layout-triggered extraction, revert combo to Wide Front
        if self.current_video:
            self.multi_camera_player.layout_combo.blockSignals(True)
            self.multi_camera_player.layout_combo.setCurrentText("Wide Front")
            self.multi_camera_player.layout_combo.blockSignals(False)

    @Slot()
    def _on_extraction_cancelled(self):
        """Handle extraction dialog cancellation."""
        if self._extraction_worker:
            self._extraction_worker.cancel()

    def _cleanup_extraction(self):
        """Clean up extraction thread and worker."""
        if self._extraction_thread:
            self._extraction_thread.quit()
            self._extraction_thread = None
        self._extraction_worker = None
        self._extraction_dialog = None

    def _load_clip_data(self, video: Video):
        """Load clip data from cache (frames, egomotion, annotations).

        Args:
            video: Video object for the selected clip
        """
        uuid = video.uuid
        chunk_id = video.chunk_id

        # Build Video objects for all cached cameras
        videos_by_camera = {}
        for cam in ALL_UI_CAMERAS:
            frame_dir = self.dataset_scanner.get_cache_frame_dir(uuid, cam, chunk_id)
            if frame_dir.exists() and list(frame_dir.glob("frame_*.jpg")):
                v = Video(
                    uuid=uuid,
                    camera_name=cam,
                    frame_dir=str(frame_dir),
                    chunk_name=f"{cam}.chunk_{chunk_id:04d}",
                    chunk_id=chunk_id,
                )
                videos_by_camera[cam] = [v]

        self.all_videos_by_camera = videos_by_camera

        # Load videos for current layout
        self._load_videos_for_current_layout()

        # Load egomotion data
        if self.egomotion_manager:
            self.egomotion_manager.load_egomotion(uuid)

        # Load vehicle data panel — always from egomotion
        all_data = self.egomotion_manager.get_all_data() if self.egomotion_manager else None
        if all_data is not None:
            self.vehicle_data_panel.load_data(all_data)
        else:
            self.vehicle_data_panel.clear_data()

        # Load meta-action keyframes (if any)
        if self.meta_action_manager.load(uuid):
            self.annotation_panel.load_keyframes(self.meta_action_manager.get_all_keyframes())
        else:
            self.annotation_panel.clear_keyframes()

        if self.current_annotation_type == AnnotationType.META_ACTION:
            self._update_meta_action_ui_for_current_frame()

        # Load videos in player
        self.multi_camera_player.load_videos(uuid, clip_id=uuid)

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

        Only the front camera differs between layouts. If it's not cached,
        triggers extraction. If it doesn't exist in the dataset, shows a warning.

        Args:
            active_cameras: List of camera names that should be loaded
        """
        if not self.current_video_uuid:
            return

        # The only camera that changes between layouts is the front camera
        current_layout = self.multi_camera_player.layout_combo.currentText()
        new_front = MultiCameraPlayer.CAMERA_LAYOUTS[current_layout][1]  # position (0,1)

        # Check if this front camera is already cached
        frame_dir = self.dataset_scanner.get_cache_frame_dir(
            self.current_video_uuid, new_front, self.current_video.chunk_id
        )
        if frame_dir.exists() and list(frame_dir.glob("frame_*.jpg")):
            # Already cached, just reload
            self._do_layout_change(active_cameras)
        else:
            # Need to check if this camera exists in the dataset at all
            camera_dir = self.data_root / "camera" / new_front
            chunk_zip = camera_dir / f"{new_front}.chunk_{self.current_video.chunk_id:04d}.zip"
            if not chunk_zip.exists():
                # Camera doesn't exist in dataset — show warning and revert
                QMessageBox.warning(
                    self, "Camera Not Available",
                    f"The {new_front} is not available for this clip.\n"
                    f"Reverting to Wide Front."
                )
                self.multi_camera_player.layout_combo.blockSignals(True)
                self.multi_camera_player.layout_combo.setCurrentText("Wide Front")
                self.multi_camera_player.layout_combo.blockSignals(False)
                return

            # Camera exists but not extracted yet — trigger extraction
            self._extraction_is_initial_load = False
            self._start_extraction(self.current_video, cameras=[new_front])

    def _do_layout_change(self, active_cameras: list):
        """Actually perform layout change after ensuring cameras are cached.

        Args:
            active_cameras: List of camera names to load
        """
        # Rebuild videos_by_camera from cache
        uuid = self.current_video_uuid
        chunk_id = self.current_video.chunk_id
        videos_by_camera = {}
        for cam in active_cameras:
            frame_dir = self.dataset_scanner.get_cache_frame_dir(uuid, cam, chunk_id)
            if frame_dir.exists() and list(frame_dir.glob("frame_*.jpg")):
                v = Video(
                    uuid=uuid,
                    camera_name=cam,
                    frame_dir=str(frame_dir),
                    chunk_name=f"{cam}.chunk_{chunk_id:04d}",
                    chunk_id=chunk_id,
                )
                videos_by_camera[cam] = [v]

        # Merge with existing
        self.all_videos_by_camera.update(videos_by_camera)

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

        # Update player display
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

        # Always get numeric data from egomotion
        if self.egomotion_manager and self.egomotion_manager.is_loaded():
            ego_data = self.egomotion_manager.get_data_at_frame(frame_number)
            if ego_data:
                import numpy as np
                speed = float(np.sqrt(ego_data['vx']**2 + ego_data['vy']**2))
                acceleration = float(ego_data['ax'])
                curvature = float(ego_data['curvature'])

                # Get action labels from meta-action smooth_data if available
                long_action = None
                lat_action = None
                if self.meta_action_manager.is_loaded():
                    raw_data = self.meta_action_manager.get_raw_data_at_frame(frame_number)
                    if raw_data:
                        long_action = raw_data.get('long_action')
                        lat_action = raw_data.get('lat_action')

                self.annotation_panel.set_vehicle_data(
                    speed, acceleration, curvature, long_action, lat_action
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
            if self.current_video_uuid and not self.meta_action_manager.is_loaded():
                if self.meta_action_manager.load(self.current_video_uuid):
                    self.annotation_panel.load_keyframes(self.meta_action_manager.get_all_keyframes())

    @Slot(int, int, float, float, float, str, str)
    def _on_meta_action_add_keyframe(self, frame_index: int, timestamp_us: int, speed: float,
                                     acceleration: float, curvature: float, long_action: str, lat_action: str):
        """Handle meta-action keyframe addition."""
        # If no meta-action file is loaded, create a new one
        if not self.meta_action_manager.is_loaded():
            if self.current_video:
                self.meta_action_manager.create_new(
                    video_uuid=self.current_video_uuid,
                    chunk_id=self.current_video.chunk_id,
                    num_frames=201,  # 10Hz * 20.1 seconds
                )
            else:
                return

        self.meta_action_manager.add_keyframe(
            frame_index, timestamp_us, speed, acceleration, curvature,
            long_action, lat_action
        )
        self.meta_action_manager.save()
        self.annotation_panel.load_keyframes(self.meta_action_manager.get_all_keyframes())
        self.status_bar.showMessage(f"Added keyframe at frame {frame_index}")

    @Slot(int)
    def _on_meta_action_remove_keyframe(self, frame_index: int):
        """Handle meta-action keyframe removal."""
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
            "• On-demand video extraction<br><br>"
            "Built with PySide6 and OpenCV",
        )

    def closeEvent(self, event):
        """Handle window close event."""
        # Cancel any pending extraction
        if self._extraction_worker:
            self._extraction_worker.cancel()

        # Cleanup video managers
        for vm in self.video_managers.values():
            vm.close()
        event.accept()
