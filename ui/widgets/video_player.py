"""Video player widget using OpenCV and PySide6."""

from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel, QSlider, QPushButton, QVBoxLayout, QWidget

import cv2
import numpy as np


class VideoPlayer(QWidget):
    """Video player widget with frame-by-frame control."""

    # Signals
    frame_changed = Signal(int)  # frame_number
    video_loaded = Signal(bool)  # success

    def __init__(self, parent=None):
        """Initialize video player."""
        super().__init__(parent)

        self.video_manager = None
        self.current_frame = None

        self._init_ui()

    def _init_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout()

        # Video display
        self.video_label = QLabel()
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setStyleSheet("background-color: black; color: white;")
        self.video_label.setText("No video loaded")
        layout.addWidget(self.video_label)

        # Progress slider
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setEnabled(False)
        self.slider.valueChanged.connect(self._on_slider_changed)
        layout.addWidget(self.slider)

        # Control buttons
        controls = QWidget()
        control_layout = QVBoxLayout()

        self.prev_btn = QPushButton("◀ Previous Frame")
        self.prev_btn.clicked.connect(self.previous_frame)
        self.prev_btn.setEnabled(False)

        self.next_btn = QPushButton("Next Frame ▶")
        self.next_btn.clicked.connect(self.next_frame)
        self.next_btn.setEnabled(False)

        control_layout.addWidget(self.prev_btn)
        control_layout.addWidget(self.next_btn)
        controls.setLayout(control_layout)
        layout.addWidget(controls)

        # Frame info
        self.frame_info = QLabel("Frame: - / -")
        self.frame_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.frame_info)

        self.setLayout(layout)

    def set_video_manager(self, video_manager):
        """Set the video manager.

        Args:
            video_manager: VideoManager instance
        """
        self.video_manager = video_manager

    def load_video(self) -> bool:
        """Load video from current video manager.

        Returns:
            True if loaded successfully
        """
        if not self.video_manager or not self.video_manager.current_video:
            return False

        # Get first frame
        self.current_frame = self.video_manager.get_frame(0)

        # Update UI
        self._update_display()
        self.slider.setEnabled(True)
        self.slider.setRange(0, self.video_manager.total_frames - 1)
        self.slider.setValue(0)
        self.prev_btn.setEnabled(True)
        self.next_btn.setEnabled(True)
        self._update_frame_info()

        self.video_loaded.emit(True)
        return True

    def go_to_frame(self, frame_number: int):
        """Jump to specific frame.

        Args:
            frame_number: Frame number to jump to
        """
        if not self.video_manager:
            return

        self.current_frame = self.video_manager.get_frame(frame_number)
        if self.current_frame is not None:
            self._update_display()
            self.slider.setValue(frame_number)
            self._update_frame_info()
            self.frame_changed.emit(frame_number)

    def previous_frame(self):
        """Go to previous frame."""
        if not self.video_manager:
            return

        current = self.video_manager.current_frame_number
        if current > 0:
            self.go_to_frame(current - 1)

    def next_frame(self):
        """Go to next frame."""
        if not self.video_manager:
            return

        current = self.video_manager.current_frame_number
        if current < self.video_manager.total_frames - 1:
            self.go_to_frame(current + 1)

    def get_current_frame_number(self) -> int:
        """Get current frame number.

        Returns:
            Current frame number
        """
        if self.video_manager:
            return self.video_manager.current_frame_number
        return 0

    def get_current_timestamp(self) -> float:
        """Get current timestamp.

        Returns:
            Current timestamp in seconds
        """
        if self.video_manager:
            return self.video_manager.frame_to_timestamp(
                self.video_manager.current_frame_number
            )
        return 0.0

    def _update_display(self):
        """Update video display with current frame."""
        if self.current_frame is None:
            return

        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(self.current_frame, cv2.COLOR_BGR2RGB)

        # Convert to QImage
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qimage = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)

        # Scale to label size while maintaining aspect ratio
        pixmap = QPixmap.fromImage(qimage)
        scaled_pixmap = pixmap.scaled(
            self.video_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self.video_label.setPixmap(scaled_pixmap)

    def _update_frame_info(self):
        """Update frame info label."""
        if self.video_manager:
            frame_num = self.video_manager.current_frame_number
            total = self.video_manager.total_frames
            timestamp = self.video_manager.frame_to_timestamp(frame_num)
            self.frame_info.setText(
                f"Frame: {frame_num} / {total} ({timestamp:.2f}s)"
            )

    @Slot(int)
    def _on_slider_changed(self, value: int):
        """Handle slider value change.

        Args:
            value: New slider value (frame number)
        """
        if self.video_manager:
            frame_num = self.video_manager.current_frame_number
            if frame_num != value:
                self.go_to_frame(value)

    def resizeEvent(self, event):
        """Handle resize event.

        Args:
            event: Resize event
        """
        super().resizeEvent(event)
        # Re-scale image on resize
        if self.current_frame is not None:
            self._update_display()
