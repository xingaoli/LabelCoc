"""Multi-camera video player widget."""

from PySide6.QtCore import Qt, Signal, Slot, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGridLayout,
    QLabel,
    QSlider,
    QWidget,
    QPushButton,
    QHBoxLayout,
    QVBoxLayout,
)

import cv2
import numpy as np

from ui.widgets.drawing_label import DrawingLabel


class MultiCameraPlayer(QWidget):
    """Multi-camera video player with 6 views."""

    # Signals
    frame_changed = Signal(int)  # frame_number
    layout_changed = Signal(list)  # list of active camera names

    # Camera layouts (2 rows x 3 columns)
    # Row 0: Left Front + Front (Wide/Tele) + Right Front
    # Row 1: Rear Left + Rear + Rear Right
    CAMERA_LAYOUTS = {
        "Wide Front (1 cam)": [
            "camera_front_wide_120fov",
        ],
        "Tele Front (1 cam)": [
            "camera_front_tele_30fov",
        ],
        "Wide Front + L/R (3 cams)": [
            "camera_cross_left_120fov",
            "camera_front_wide_120fov",
            "camera_cross_right_120fov",
        ],
        "All 6 Cams": [
            "camera_cross_left_120fov",
            "camera_front_wide_120fov",
            "camera_cross_right_120fov",
            "camera_rear_left_70fov",
            "camera_rear_tele_30fov",
            "camera_rear_right_70fov",
        ],
    }

    def __init__(self, parent=None):
        """Initialize multi-camera player."""
        super().__init__(parent)

        self.video_managers = {}  # camera_name -> VideoManager
        self.current_video_uuid = None
        self.current_clip_id = None  # Store clip_id for trajectory loading
        self.current_frame_number = 0
        self.fps = 30.0
        self.total_frames = 0

        # Playback control
        self.is_playing = False
        self.skip_frames = 5  # Skip frames for playback (default 5 frames)
        self.playback_timer = QTimer()
        self.playback_timer.timeout.connect(self._on_playback_tick)

        # Trajectory projection support
        self.trajectory_enabled = False
        self.egomotion_data = None
        self.camera_intrinsics = {}  # camera_name -> intrinsics
        self.camera_extrinsics = {}  # camera_name -> extrinsics
        self.ftheta_cameras = {}  # camera_name -> FThetaCamera

        self._init_ui()

    def _init_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout()

        # Camera layout selector
        control_layout = QHBoxLayout()
        control_layout.addWidget(QLabel("Layout:"))
        self.layout_combo = QComboBox()
        self.layout_combo.addItems(self.CAMERA_LAYOUTS.keys())
        self.layout_combo.currentTextChanged.connect(self._on_layout_changed)
        control_layout.addWidget(self.layout_combo)

        # Jump selector (skip frames during playback)
        control_layout.addWidget(QLabel("  Jump:"))
        self.jump_combo = QComboBox()
        self.jump_combo.addItems(["5 frames", "10 frames"])
        self.jump_combo.setCurrentText("5 frames")
        self.jump_combo.currentTextChanged.connect(self._on_jump_changed)
        control_layout.addWidget(self.jump_combo)

        # Trajectory display toggle
        control_layout.addWidget(QLabel("  Trajectory:"))
        self.trajectory_checkbox = QCheckBox("Show")
        self.trajectory_checkbox.setChecked(False)
        self.trajectory_checkbox.stateChanged.connect(self._on_trajectory_toggled)
        control_layout.addWidget(self.trajectory_checkbox)

        control_layout.addStretch()
        layout.addLayout(control_layout)

        # Camera views grid (2 rows x 3 columns)
        # Row 0: Left Front + Front + Right Front
        # Row 1: Rear Left + Rear + Rear Right
        grid_layout = QGridLayout()
        grid_layout.setSpacing(10)  # Consistent spacing between items
        grid_layout.setContentsMargins(5, 5, 5, 5)
        self.camera_labels = {}
        self.camera_displays = {}

        # Create 6 camera displays in 2x3 grid (always create all 6 positions)
        positions = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)]
        for row, col in positions:
            # Container
            container = QWidget()
            container.setMinimumSize(210, 180)  # Adjusted for 3-column layout
            container_layout = QVBoxLayout()
            container_layout.setContentsMargins(5, 5, 5, 5)
            container_layout.setSpacing(5)

            # Label
            label = QLabel("")
            label.setStyleSheet(
                """
                font-weight: bold;
                font-size: 12px;
                color: white;
                background-color: rgba(0, 0, 0, 150);
                padding: 3px;
            """
            )
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            container_layout.addWidget(label)

            # Display
            display = DrawingLabel()
            display.setAlignment(Qt.AlignmentFlag.AlignCenter)
            display.setStyleSheet("background-color: black; color: white;")
            display.setMinimumSize(200, 120)  # Adjusted for 3-column layout
            display.setText("No video")
            container_layout.addWidget(display, 1)  # Stretch factor 1

            container.setLayout(container_layout)
            grid_layout.addWidget(container, row, col)

        layout.addLayout(grid_layout)

        # Progress slider
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setEnabled(False)
        self.slider.valueChanged.connect(self._on_slider_changed)
        layout.addWidget(self.slider)

        # Control buttons
        controls = QHBoxLayout()

        self.prev_btn = QPushButton("◀")
        self.prev_btn.setToolTip("Previous Frame")
        self.prev_btn.setMinimumHeight(35)
        self.prev_btn.clicked.connect(self.previous_frame)
        self.prev_btn.setEnabled(False)

        self.play_pause_btn = QPushButton("▶ Play")
        self.play_pause_btn.setToolTip("Play/Pause")
        self.play_pause_btn.clicked.connect(self.toggle_playback)
        self.play_pause_btn.setEnabled(False)
        self.play_pause_btn.setMinimumWidth(80)
        self.play_pause_btn.setMinimumHeight(35)

        self.next_btn = QPushButton("▶")
        self.next_btn.setToolTip("Next Frame")
        self.next_btn.setMinimumHeight(35)
        self.next_btn.clicked.connect(self.next_frame)
        self.next_btn.setEnabled(False)

        controls.addWidget(self.prev_btn)
        controls.addWidget(self.play_pause_btn)
        controls.addWidget(self.next_btn)
        layout.addLayout(controls)

        # Frame info
        self.frame_info = QLabel("Frame: - / -")
        self.frame_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.frame_info)

        self.setLayout(layout)

    def _on_layout_changed(self, layout_name: str):
        """Handle layout change.

        Args:
            layout_name: Name of new layout
        """
        # Get active cameras for new layout
        active_cameras = self.CAMERA_LAYOUTS.get(layout_name, [])

        # Emit signal to notify parent to reload only needed videos
        self.layout_changed.emit(active_cameras)

        # Reload display with current videos
        if self.current_video_uuid:
            self.load_videos(self.current_video_uuid)

    def _on_jump_changed(self, jump_text: str):
        """Handle jump setting change.

        Args:
            jump_text: Jump text (e.g., "5 frames", "10 frames")
        """
        # Parse jump value
        self.skip_frames = int(jump_text.split()[0])

    def _on_trajectory_toggled(self, state: int):
        """Handle trajectory checkbox toggle.

        Args:
            state: Checkbox state (Qt.Checked or Qt.Unchecked)
        """
        self.trajectory_enabled = (state == Qt.CheckState.Checked.value)
        # Refresh current frame to update trajectory display
        if self.current_video_uuid:
            self.go_to_frame(self.current_frame_number)

    def _load_trajectory_data(self, clip_id: str):
        """Load trajectory projection data for a clip.

        Args:
            clip_id: Clip ID to load data for
        """
        try:
            from utils.data_loaders import load_egomotion, load_camera_intrinsics, load_camera_extrinsics
            from utils.camera.ftheta import FThetaCamera

            # Load egomotion data
            self.egomotion_data = load_egomotion(clip_id)

            # Load camera calibration for front cameras
            front_cameras = ['camera_front_wide_120fov', 'camera_front_tele_30fov']
            for camera_name in front_cameras:
                try:
                    intrinsics = load_camera_intrinsics(clip_id, camera_name)
                    extrinsics = load_camera_extrinsics(clip_id, camera_name)

                    self.camera_intrinsics[camera_name] = intrinsics
                    self.camera_extrinsics[camera_name] = extrinsics
                    self.ftheta_cameras[camera_name] = FThetaCamera.from_numpy(intrinsics)
                except Exception as e:
                    print(f"Failed to load calibration for {camera_name}: {e}")

            print(f"Loaded trajectory data for clip {clip_id}")

        except Exception as e:
            print(f"Failed to load trajectory data: {e}")
            self.egomotion_data = None
            self.camera_intrinsics = {}
            self.camera_extrinsics = {}
            self.ftheta_cameras = {}

    def _compute_trajectory_projection(self, camera_name: str, frame_number: int):
        """Compute trajectory projection for a camera and frame.

        Args:
            camera_name: Camera name
            frame_number: Current frame number

        Returns:
            (pixel_coords, valid_mask) tuple or None if not available
        """
        if not self.trajectory_enabled:
            return None

        if camera_name not in self.ftheta_cameras:
            return None

        try:
            from utils.trajectory_projection import project_future_trajectory

            # Calculate t0 timestamp (microseconds)
            t0_timestamp = int(frame_number / self.fps * 1_000_000)

            # Compute trajectory projection
            pixel_coords, valid_mask, _ = project_future_trajectory(
                egomotion_data=self.egomotion_data,
                t0_timestamp=t0_timestamp,
                future_duration=5.0,
                time_interval=0.1,
                camera_intrinsics=self.camera_intrinsics[camera_name],
                camera_extrinsics=self.camera_extrinsics[camera_name],
                ftheta_camera=self.ftheta_cameras[camera_name]
            )

            if valid_mask.sum() > 0:
                print(f"[Trajectory] Frame {frame_number}: {valid_mask.sum()} valid points for {camera_name}")
            else:
                print(f"[Trajectory] Frame {frame_number}: No valid points for {camera_name}")

            return pixel_coords, valid_mask

        except Exception as e:
            print(f"[Trajectory] Projection failed for {camera_name}: {e}")
            import traceback
            traceback.print_exc()
            return None

    def set_video_managers(self, video_managers: dict):
        """Set video managers for all cameras.

        Args:
            video_managers: dict of camera_name -> VideoManager
        """
        self.video_managers = video_managers

    def load_videos(self, video_uuid: str, clip_id: str = None) -> bool:
        """Load videos for all cameras.

        Args:
            video_uuid: UUID of the video to load
            clip_id: Optional clip_id for trajectory projection

        Returns:
            True if at least one camera loaded successfully
        """
        self.current_video_uuid = video_uuid
        self.current_clip_id = clip_id
        self.current_frame_number = 0
        # Reset timing info - will be set from first loaded video
        self.fps = 30.0
        self.total_frames = 0

        # Load trajectory data if clip_id is provided
        if clip_id:
            self._load_trajectory_data(clip_id)

        # Get current layout
        layout_name = self.layout_combo.currentText()
        cameras = self.CAMERA_LAYOUTS[layout_name]

        # Get grid layout
        grid_layout = self.layout().itemAt(1).layout()
        positions = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)]

        # Clear all 6 positions first
        for row, col in positions:
            item = grid_layout.itemAtPosition(row, col)
            if item:
                container = item.widget()
                if container:
                    container_layout = container.layout()
                    label = container_layout.itemAt(0).widget()
                    display = container_layout.itemAt(1).widget()
                    label.setText("")
                    display.setText("Empty")
                    container.setEnabled(True)

        # Update display labels and load videos for active cameras
        success_count = 0

        if len(cameras) == 1:
            # Single camera: place in center of first row (0, 1)
            camera_name = cameras[0]
            row, col = 0, 1
            item = grid_layout.itemAtPosition(row, col)

            if item:
                container = item.widget()
                if container:
                    container_layout = container.layout()
                    label = container_layout.itemAt(0).widget()
                    display = container_layout.itemAt(1).widget()

                    label.setText(camera_name)
                    display.setText("Loading...")
                    self.camera_labels[camera_name] = label
                    self.camera_displays[camera_name] = display

                    # Load video
                    if camera_name in self.video_managers:
                        vm = self.video_managers[camera_name]
                        if vm.current_video and vm.current_video.uuid == video_uuid:
                            frame = vm.get_frame(0)
                            if frame is not None:
                                self._update_display(camera_name, frame)
                                success_count += 1

                            # Use first successful video for timing info
                            if self.total_frames == 0:
                                self.fps = vm.fps
                                self.total_frames = vm.total_frames
                    else:
                        display.setText("Not available")
        else:
            # Multiple cameras: fill in order
            for i, camera_name in enumerate(cameras):
                row, col = positions[i]
                item = grid_layout.itemAtPosition(row, col)

                if item:
                    container = item.widget()
                    if container:
                        container_layout = container.layout()
                        label = container_layout.itemAt(0).widget()
                        display = container_layout.itemAt(1).widget()

                        label.setText(camera_name)
                        display.setText("Loading...")
                        self.camera_labels[camera_name] = label
                        self.camera_displays[camera_name] = display

                        # Load video
                        if camera_name in self.video_managers:
                            vm = self.video_managers[camera_name]
                            if vm.current_video and vm.current_video.uuid == video_uuid:
                                frame = vm.get_frame(0)
                                if frame is not None:
                                    self._update_display(camera_name, frame)
                                    success_count += 1

                                # Use first successful video for timing info
                                if self.total_frames == 0:
                                    self.fps = vm.fps
                                    self.total_frames = vm.total_frames
                        else:
                            display.setText("Not available")

        if success_count > 0:
            self.slider.setEnabled(True)
            self.slider.setRange(0, self.total_frames - 1)
            self.slider.setValue(0)
            self.prev_btn.setEnabled(True)
            self.next_btn.setEnabled(True)
            self.play_pause_btn.setEnabled(True)
            self._update_frame_info()
            return True

        return False

    def go_to_frame(self, frame_number: int):
        """Jump to specific frame in all cameras.

        Args:
            frame_number: Frame number to jump to
        """
        self.current_frame_number = max(0, min(frame_number, self.total_frames - 1))

        # Get current layout
        layout_name = self.layout_combo.currentText()
        cameras = self.CAMERA_LAYOUTS[layout_name]

        # Update all active cameras
        for camera_name in cameras:
            if camera_name in self.video_managers and camera_name in self.camera_displays:
                vm = self.video_managers[camera_name]
                frame = vm.get_frame(self.current_frame_number)
                if frame is not None:
                    self._update_display(camera_name, frame)

        self.slider.setValue(self.current_frame_number)
        self._update_frame_info()
        self.frame_changed.emit(self.current_frame_number)

    def previous_frame(self):
        """Go to previous frame."""
        if self.is_playing:
            self.stop_playback()
        if self.current_frame_number > 0:
            self.go_to_frame(self.current_frame_number - 1)

    def next_frame(self):
        """Go to next frame."""
        if self.is_playing:
            self.stop_playback()
        if self.current_frame_number < self.total_frames - 1:
            self.go_to_frame(self.current_frame_number + 1)

    def toggle_playback(self):
        """Toggle play/pause."""
        if self.is_playing:
            self.stop_playback()
        else:
            self.start_playback()

    def start_playback(self):
        """Start automatic playback."""
        if self.current_frame_number >= self.total_frames - 1:
            # Restart from beginning if at end
            self.go_to_frame(0)

        self.is_playing = True
        self.play_pause_btn.setText("⏸ Pause")
        self.play_pause_btn.setToolTip("Pause")

        # Calculate interval based on FPS and skip frames
        # Playing at 30fps but skipping 5 frames means showing 6fps
        interval = int(1000 / (self.fps / self.skip_frames)) if self.fps > 0 else 33
        self.playback_timer.start(interval)

        # Disable manual buttons during playback
        self.prev_btn.setEnabled(False)
        self.next_btn.setEnabled(False)

    def stop_playback(self):
        """Stop automatic playback."""
        self.is_playing = False
        self.playback_timer.stop()
        self.play_pause_btn.setText("▶ Play")
        self.play_pause_btn.setToolTip("Play")

        # Re-enable manual buttons
        self.prev_btn.setEnabled(True)
        self.next_btn.setEnabled(True)

    def _on_playback_tick(self):
        """Handle playback timer tick."""
        if self.current_frame_number < self.total_frames - 1:
            # Skip frames for performance
            next_frame = self.current_frame_number + self.skip_frames
            self.go_to_frame(next_frame)
        else:
            # Reached end, stop playback
            self.stop_playback()

    def _update_display(self, camera_name: str, frame: np.ndarray):
        """Update display for a camera.

        Args:
            camera_name: Camera name
            frame: Frame as numpy array (BGR)
        """
        display = self.camera_displays.get(camera_name)
        if not display or frame is None:
            return

        # Clear previous overlays
        display.clear_overlays()

        # Compute and draw trajectory for front cameras
        if self.trajectory_enabled and camera_name in ['camera_front_wide_120fov', 'camera_front_tele_30fov']:
            trajectory_result = self._compute_trajectory_projection(camera_name, self.current_frame_number)

            if trajectory_result is not None:
                pixel_coords, valid_mask = trajectory_result

                # Filter valid points
                if valid_mask.sum() > 0:
                    valid_coords = pixel_coords[valid_mask]
                    display.add_trajectory(
                        valid_coords,
                        config={
                            'start_color': (0, 255, 0),  # Green
                            'end_color': (255, 0, 0),    # Red
                            'line_width': 3,
                            'show_markers': True,
                        }
                    )

        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Convert to QImage
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qimage = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)

        # Create pixmap
        pixmap = QPixmap.fromImage(qimage)

        # Set pixmap (DrawingLabel will handle overlay rendering)
        display.set_pixmap(pixmap)

    def _update_frame_info(self):
        """Update frame info label."""
        timestamp = self.current_frame_number / self.fps if self.fps > 0 else 0.0
        self.frame_info.setText(
            f"Frame: {self.current_frame_number} / {self.total_frames} ({timestamp:.2f}s)"
        )

    @Slot(int)
    def _on_slider_changed(self, value: int):
        """Handle slider value change.

        Args:
            value: New slider value (frame number)
        """
        if self.current_frame_number != value:
            self.go_to_frame(value)

    def get_current_frame_number(self) -> int:
        """Get current frame number.

        Returns:
            Current frame number
        """
        return self.current_frame_number

    def get_current_timestamp(self) -> float:
        """Get current timestamp.

        Returns:
            Current timestamp in seconds
        """
        return self.current_frame_number / self.fps if self.fps > 0 else 0.0
