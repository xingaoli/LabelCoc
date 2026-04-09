"""Extraction progress dialog."""

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QDialog,
)


class ExtractionDialog(QDialog):
    """Modal dialog showing extraction progress."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Decoding Video")
        self.setFixedSize(400, 160)
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.CustomizeWindowHint
            | Qt.WindowType.WindowTitleHint
        )
        self.setModal(True)

        layout = QVBoxLayout()
        layout.setSpacing(12)

        self.status_label = QLabel("Preparing extraction...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        # Cancel button disabled - extraction must complete
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        self.cancel_btn.setVisible(False)  # Hide cancel button
        layout.addWidget(self.cancel_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.setLayout(layout)

    @Slot(str, int)
    def update_progress(self, message: str, percent: int):
        """Update progress bar and status label.

        Args:
            message: Status message
            percent: Progress percentage (0-100)
        """
        self.status_label.setText(message)
        self.progress_bar.setValue(percent)

    @Slot(str)
    def show_error(self, message: str):
        """Show error message.

        Args:
            message: Error message
        """
        self.status_label.setText(message)
        self.cancel_btn.setText("Close")
        self.cancel_btn.setVisible(True)  # Show close button for error
        self.progress_bar.setValue(0)
