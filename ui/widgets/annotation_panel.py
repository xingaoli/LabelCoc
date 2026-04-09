"""Annotation panel widget for editing annotations."""

from enum import Enum

from PySide6.QtCore import Signal, Slot
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QListWidget,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from models.annotation import CocKeyframe, MetaActionKeyframe


class AnnotationType(Enum):
    """Annotation type enum."""
    COC = "CoC"
    META_ACTION = "Meta-action"


class AnnotationPanel(QWidget):
    """Annotation editing panel."""

    # Signals
    jump_to_frame = Signal(int)  # frame_number
    annotation_type_changed = Signal(str)  # annotation_type

    # Meta-action signals
    meta_action_add_keyframe = Signal(int, int, float, float, float, str, str)  # frame, timestamp_us, speed, accel, curvature, long_action, lat_action
    meta_action_remove_keyframe = Signal(int)  # frame_index

    # CoC signals
    coc_add = Signal(int, int, float, str)  # frame_index, timestamp_us, timestamp_sec, cot_text
    coc_remove = Signal(int)  # frame_index

    def __init__(self, parent=None):
        """Initialize annotation panel."""
        super().__init__(parent)

        self.current_frame = 0
        self.current_timestamp = 0.0
        self.current_keyframe: MetaActionKeyframe = None
        self.all_keyframes: list[MetaActionKeyframe] = []
        self.current_vehicle_data = None  # Dict with speed, acceleration, yaw_rate, long_action, lat_action

        # CoC state
        self.all_coc_keyframes: list[CocKeyframe] = []
        self.current_coc_keyframe: CocKeyframe = None

        self._init_ui()

    def _init_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout()

        # Header with annotation type selector
        header_layout = QVBoxLayout()
        header_row = QVBoxLayout()
        header_row.addWidget(QLabel("<b>Annotations</b>"))

        # Annotation type selector
        type_row = QVBoxLayout()
        type_label = QLabel("Annotation Type:")
        self.annotation_type_combo = QComboBox()
        # Add Meta-action first (default)
        self.annotation_type_combo.addItem("Meta-action", AnnotationType.META_ACTION)
        self.annotation_type_combo.addItem("CoC", AnnotationType.COC)
        # Meta-action is already selected (index 0)
        self.annotation_type_combo.currentIndexChanged.connect(self._on_annotation_type_changed)
        type_row.addWidget(type_label)
        type_row.addWidget(self.annotation_type_combo)
        header_row.addLayout(type_row)
        header_layout.addLayout(header_row)

        # Current frame info
        info_layout = QFormLayout()
        self.frame_label = QLabel("Frame: -")
        self.timestamp_label = QLabel("Time: -")
        info_layout.addRow("Current:", self.frame_label)
        info_layout.addRow("", self.timestamp_label)
        header_layout.addLayout(info_layout)

        layout.addLayout(header_layout)

        # CoC annotation panel
        self.coc_panel = QWidget()
        coc_layout = QVBoxLayout()

        # CoC keyframe info group
        self.coc_group = QGroupBox("CoC Keyframe")
        coc_keyframe_layout = QFormLayout()

        self.coc_status_label = QLabel("Not a keyframe")
        coc_keyframe_layout.addRow("Status:", self.coc_status_label)

        # CoC text display (read-only)
        self.cot_display_label = QLabel("-")
        self.cot_display_label.setWordWrap(True)
        coc_keyframe_layout.addRow("CoT:", self.cot_display_label)

        # Long/Lat action display (read-only, from original data)
        self.coc_long_action_label = QLabel("-")
        coc_keyframe_layout.addRow("Long Action:", self.coc_long_action_label)

        self.coc_lat_action_label = QLabel("-")
        coc_keyframe_layout.addRow("Lat Action:", self.coc_lat_action_label)

        # CoC text input
        self.coc_text_input = QTextEdit()
        self.coc_text_input.setPlaceholderText("Enter CoC text...")
        self.coc_text_input.setMaximumHeight(80)
        coc_keyframe_layout.addRow(self.coc_text_input)

        # Buttons
        self.coc_add_btn = QPushButton("Add CoC Keyframe")
        self.coc_add_btn.clicked.connect(self._on_coc_add)
        coc_keyframe_layout.addRow(self.coc_add_btn)

        self.coc_remove_btn = QPushButton("Delete CoC Keyframe")
        self.coc_remove_btn.clicked.connect(self._on_coc_remove)
        coc_keyframe_layout.addRow(self.coc_remove_btn)

        self.coc_group.setLayout(coc_keyframe_layout)
        coc_layout.addWidget(self.coc_group)

        # All CoC keyframes list
        coc_layout.addWidget(QLabel("All CoC Keyframes:"))
        self.coc_keyframes_list = QListWidget()
        self.coc_keyframes_list.itemDoubleClicked.connect(self._on_coc_item_double_clicked)
        coc_layout.addWidget(self.coc_keyframes_list)

        self.coc_panel.setLayout(coc_layout)

        # Meta-action panel
        self.meta_action_panel = QWidget()
        ma_layout = QVBoxLayout()

        # Keyframe info group
        self.keyframe_group = QGroupBox("Meta-Action Keyframe")
        keyframe_layout = QFormLayout()

        self.keyframe_status_label = QLabel("Not a keyframe")
        keyframe_layout.addRow("Status:", self.keyframe_status_label)

        # Long action display (read-only)
        self.long_action_label = QLabel("-")
        keyframe_layout.addRow("Long Action:", self.long_action_label)

        # Lat action display (read-only)
        self.lat_action_label = QLabel("-")
        keyframe_layout.addRow("Lat Action:", self.lat_action_label)

        # Speed display
        self.speed_label = QLabel("-")
        keyframe_layout.addRow("Speed (m/s):", self.speed_label)

        # Acceleration display
        self.acceleration_label = QLabel("-")
        keyframe_layout.addRow("Acceleration (m/s²):", self.acceleration_label)

        # Curvature display
        self.curvature_label = QLabel("-")
        keyframe_layout.addRow("Curvature (1/m):", self.curvature_label)

        # Buttons
        button_layout = QVBoxLayout()
        self.add_keyframe_btn = QPushButton("Add as Keyframe")
        self.add_keyframe_btn.clicked.connect(self._on_add_keyframe)
        button_layout.addWidget(self.add_keyframe_btn)

        self.remove_keyframe_btn = QPushButton("Delete Keyframe")
        self.remove_keyframe_btn.clicked.connect(self._on_remove_keyframe)
        button_layout.addWidget(self.remove_keyframe_btn)

        keyframe_layout.addRow(button_layout)
        self.keyframe_group.setLayout(keyframe_layout)
        ma_layout.addWidget(self.keyframe_group)

        # All keyframes list
        ma_layout.addWidget(QLabel("All Keyframes:"))
        self.keyframes_list = QListWidget()
        self.keyframes_list.itemDoubleClicked.connect(self._on_keyframe_item_double_clicked)
        ma_layout.addWidget(self.keyframes_list)

        self.meta_action_panel.setLayout(ma_layout)

        # Stacked layout for panels
        from PySide6.QtWidgets import QStackedWidget
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.addWidget(self.coc_panel)
        self.stacked_widget.addWidget(self.meta_action_panel)
        layout.addWidget(self.stacked_widget)

        layout.addStretch()

        self.setLayout(layout)

        # Initial state
        self._update_panel_visibility()

    def set_current_frame(self, frame_number: int, timestamp: float):
        """Update current frame info.

        Args:
            frame_number: Frame number
            timestamp: Timestamp in seconds
        """
        self.current_frame = frame_number
        self.current_timestamp = timestamp
        self.frame_label.setText(f"Frame: {frame_number}")
        self.timestamp_label.setText(f"Time: {timestamp:.2f}s")

        # Update meta-action UI if visible
        if self.stacked_widget.currentWidget() == self.meta_action_panel:
            self._update_meta_action_ui()

        # Update CoC UI if visible
        if self.stacked_widget.currentWidget() == self.coc_panel:
            self._update_coc_ui()

    # --- CoC methods ---

    def load_coc_keyframes(self, keyframes: list[CocKeyframe]):
        """Load CoC keyframes into list.

        Args:
            keyframes: List of CocKeyframe objects
        """
        self.all_coc_keyframes = keyframes
        self.coc_keyframes_list.clear()

        sorted_kfs = sorted(keyframes, key=lambda kf: kf.frame_index)

        for kf in sorted_kfs:
            cot_preview = (kf.cot[:40] + "...") if len(kf.cot) > 40 else (kf.cot or "(no CoT)")
            item_text = f"Frame {kf.frame_index} ({kf.timestamp_sec:.2f}s): {cot_preview}"
            self.coc_keyframes_list.addItem(item_text)

    def clear_coc_keyframes(self):
        """Clear CoC keyframes list."""
        self.coc_keyframes_list.clear()
        self.all_coc_keyframes = []
        self.current_coc_keyframe = None

    def _update_coc_ui(self):
        """Update CoC UI based on current frame."""
        self.current_coc_keyframe = None
        for kf in self.all_coc_keyframes:
            if kf.frame_index == self.current_frame:
                self.current_coc_keyframe = kf
                break

        if self.current_coc_keyframe:
            # Current frame is a CoC keyframe
            self.coc_status_label.setText(f"Frame {self.current_frame} IS a CoC keyframe")
            self.cot_display_label.setText(self.current_coc_keyframe.cot or "-")
            self.coc_long_action_label.setText(self.current_coc_keyframe.long_action or "-")
            self.coc_lat_action_label.setText(self.current_coc_keyframe.lat_action or "-")

            self.coc_add_btn.setVisible(False)
            self.coc_remove_btn.setVisible(True)
            self.coc_text_input.setVisible(False)
        else:
            # Current frame is not a CoC keyframe
            self.coc_status_label.setText(f"Frame {self.current_frame} is NOT a CoC keyframe")
            self.cot_display_label.setText("-")
            self.coc_long_action_label.setText("-")
            self.coc_lat_action_label.setText("-")

            self.coc_add_btn.setVisible(True)
            self.coc_remove_btn.setVisible(False)
            self.coc_text_input.setVisible(True)

    @Slot()
    def _on_coc_add(self):
        """Handle add CoC keyframe button click."""
        cot_text = self.coc_text_input.toPlainText().strip()
        if not cot_text:
            return

        timestamp_us = int(self.current_timestamp * 1_000_000)
        self.coc_add.emit(self.current_frame, timestamp_us, self.current_timestamp, cot_text)
        self.coc_text_input.clear()

    @Slot()
    def _on_coc_remove(self):
        """Handle delete CoC keyframe button click."""
        self.coc_remove.emit(self.current_frame)

    @Slot()
    def _on_coc_item_double_clicked(self, item):
        """Handle double click on CoC keyframe item.

        Args:
            item: List item that was double clicked
        """
        item_text = item.text()
        parts = item_text.split("(")[0].strip()
        frame_num = int(parts.split()[1])

        self.jump_to_frame.emit(frame_num)

    # --- Meta-action methods ---

    def set_vehicle_data(self, speed: float, acceleration: float, curvature: float,
                        long_action: str = None, lat_action: str = None):
        """Set current vehicle data for meta-action annotation.

        Args:
            speed: Speed in m/s
            acceleration: Acceleration in m/s²
            curvature: Path curvature in 1/m
            long_action: Detected longitudinal action (optional)
            lat_action: Detected lateral action (optional)
        """
        self.current_vehicle_data = {
            'speed': speed,
            'acceleration': acceleration,
            'curvature': curvature,
            'long_action': long_action,
            'lat_action': lat_action,
        }
        self._update_meta_action_ui()

    def load_keyframes(self, keyframes: list[MetaActionKeyframe]):
        """Load meta-action keyframes into list.

        Args:
            keyframes: List of MetaActionKeyframe objects
        """
        self.all_keyframes = keyframes
        self.keyframes_list.clear()

        # Sort by frame index
        sorted_kfs = sorted(keyframes, key=lambda kf: kf.frame_index)

        for kf in sorted_kfs:
            item_text = (f"Frame {kf.frame_index} ({kf.timestamp_sec:.2f}s): "
                        f"{kf.long_action or '(no long action)'} / "
                        f"{kf.lat_action or '(no lat action)'}")
            self.keyframes_list.addItem(item_text)

    def clear_keyframes(self):
        """Clear keyframes list."""
        self.keyframes_list.clear()
        self.all_keyframes = []

    def _update_panel_visibility(self):
        """Update which panel is visible based on annotation type."""
        current_type = self.annotation_type_combo.currentData()
        if current_type == AnnotationType.COC:
            self.stacked_widget.setCurrentWidget(self.coc_panel)
            self._update_coc_ui()
        else:
            self.stacked_widget.setCurrentWidget(self.meta_action_panel)
            # Update meta-action UI when switching to meta-action panel
            self._update_meta_action_ui()

    def _update_meta_action_ui(self):
        """Update meta-action UI based on current frame and vehicle data."""
        # Check if current frame is a keyframe
        self.current_keyframe = None
        for kf in self.all_keyframes:
            if kf.frame_index == self.current_frame:
                self.current_keyframe = kf
                break

        if self.current_keyframe:
            # Current frame is a keyframe - show stored data
            self.keyframe_status_label.setText(f"Frame {self.current_frame} IS a keyframe")
            self.long_action_label.setText(self.current_keyframe.long_action or "-")
            self.lat_action_label.setText(self.current_keyframe.lat_action or "-")
            self.speed_label.setText(f"{self.current_keyframe.speed:.3f}")
            self.acceleration_label.setText(f"{self.current_keyframe.acceleration:.3f}")
            self.curvature_label.setText(f"{self.current_keyframe.curvature:.6f}")

            # Show remove button, hide add button
            self.add_keyframe_btn.setVisible(False)
            self.remove_keyframe_btn.setVisible(True)
        else:
            # Current frame is not a keyframe - show auto-detected actions
            self.keyframe_status_label.setText(f"Frame {self.current_frame} is NOT a keyframe")

            if self.current_vehicle_data:
                self.speed_label.setText(f"{self.current_vehicle_data['speed']:.3f}")
                self.acceleration_label.setText(f"{self.current_vehicle_data['acceleration']:.3f}")
                self.curvature_label.setText(f"{self.current_vehicle_data['curvature']:.6f}")
                self.long_action_label.setText(self.current_vehicle_data.get('long_action', '-'))
                self.lat_action_label.setText(self.current_vehicle_data.get('lat_action', '-'))
            else:
                self.speed_label.setText("-")
                self.acceleration_label.setText("-")
                self.curvature_label.setText("-")
                self.long_action_label.setText("-")
                self.lat_action_label.setText("-")

            # Show add button, hide remove button
            self.add_keyframe_btn.setVisible(True)
            self.remove_keyframe_btn.setVisible(False)

    @Slot()
    def _on_annotation_type_changed(self):
        """Handle annotation type combo box change."""
        self._update_panel_visibility()
        current_type = self.annotation_type_combo.currentData()
        type_name = current_type.value if isinstance(current_type, AnnotationType) else str(current_type)
        self.annotation_type_changed.emit(type_name)

    @Slot()
    def _on_add_keyframe(self):
        """Handle add keyframe button click."""
        if not self.current_vehicle_data:
            return

        timestamp_us = int(self.current_timestamp * 1_000_000)

        # Get auto-detected actions
        long_action = self.current_vehicle_data.get('long_action', '')
        lat_action = self.current_vehicle_data.get('lat_action', '')

        self.meta_action_add_keyframe.emit(
            self.current_frame,
            timestamp_us,
            self.current_vehicle_data['speed'],
            self.current_vehicle_data['acceleration'],
            self.current_vehicle_data['curvature'],
            long_action,
            lat_action,
        )

    @Slot()
    def _on_remove_keyframe(self):
        """Handle remove keyframe button click."""
        self.meta_action_remove_keyframe.emit(self.current_frame)

    @Slot()
    def _on_keyframe_item_double_clicked(self, item):
        """Handle double click on keyframe item.

        Args:
            item: List item that was double clicked
        """
        # Extract frame number from item text
        item_text = item.text()
        parts = item_text.split("(")[0].strip()
        frame_num = int(parts.split()[1])

        self.jump_to_frame.emit(frame_num)
