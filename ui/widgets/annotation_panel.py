"""Annotation panel widget for editing annotations."""

from datetime import datetime

from PySide6.QtCore import Signal, Slot
from PySide6.QtWidgets import (
    QFormLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from models.annotation import Annotation


class AnnotationPanel(QWidget):
    """Annotation editing panel."""

    # Signals
    annotation_added = Signal(int, float, str)  # frame_number, timestamp, text
    annotation_removed = Signal(int)  # frame_number
    jump_to_frame = Signal(int)  # frame_number

    def __init__(self, parent=None):
        """Initialize annotation panel."""
        super().__init__(parent)

        self.current_frame = 0
        self.current_timestamp = 0.0

        self._init_ui()

    def _init_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout()

        # Current frame info
        info_layout = QFormLayout()
        self.frame_label = QLabel("Frame: -")
        self.timestamp_label = QLabel("Time: -")
        info_layout.addRow("Current:", self.frame_label)
        info_layout.addRow("", self.timestamp_label)
        layout.addLayout(info_layout)

        # Annotation text input
        layout.addWidget(QLabel("Annotation Text:"))
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("Enter behavior reasoning...")
        self.text_input.setMaximumHeight(100)
        layout.addWidget(self.text_input)

        # Add button
        self.add_btn = QPushButton("Add Annotation")
        self.add_btn.clicked.connect(self._on_add_annotation)
        layout.addWidget(self.add_btn)

        # Annotations list
        layout.addWidget(QLabel("Existing Annotations:"))
        self.annotations_list = QListWidget()
        self.annotations_list.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.annotations_list)

        # Delete button
        self.delete_btn = QPushButton("Delete Selected")
        self.delete_btn.clicked.connect(self._on_delete_annotation)
        layout.addWidget(self.delete_btn)

        layout.addStretch()

        self.setLayout(layout)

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

    def load_annotations(self, annotations: list[Annotation]):
        """Load annotations into list.

        Args:
            annotations: List of Annotation objects
        """
        self.annotations_list.clear()

        # Sort by frame number
        sorted_anns = sorted(annotations, key=lambda a: a.frame_number)

        for ann in sorted_anns:
            item_text = f"Frame {ann.frame_number} ({ann.timestamp:.2f}s): {ann.text}"
            self.annotations_list.addItem(item_text)

    def clear_annotations(self):
        """Clear annotations list."""
        self.annotations_list.clear()

    def get_text(self) -> str:
        """Get annotation text from input.

        Returns:
            Annotation text
        """
        return self.text_input.toPlainText().strip()

    def clear_text(self):
        """Clear text input."""
        self.text_input.clear()

    @Slot()
    def _on_add_annotation(self):
        """Handle add annotation button click."""
        text = self.get_text()
        if not text:
            return

        self.annotation_added.emit(self.current_frame, self.current_timestamp, text)
        self.clear_text()

    @Slot()
    def _on_delete_annotation(self):
        """Handle delete annotation button click."""
        current_row = self.annotations_list.currentRow()
        if current_row >= 0:
            # Get frame number from item text
            item_text = self.annotations_list.currentItem().text()
            # Extract frame number from "Frame 123 (12.34s): ..."
            parts = item_text.split("(")[0].strip()  # "Frame 123"
            frame_num = int(parts.split()[1])

            self.annotation_removed.emit(frame_num)

    @Slot()
    def _on_item_double_clicked(self, item):
        """Handle double click on annotation item.

        Args:
            item: List item that was double clicked
        """
        # Extract frame number from item text
        item_text = item.text()
        parts = item_text.split("(")[0].strip()
        frame_num = int(parts.split()[1])

        self.jump_to_frame.emit(frame_num)
