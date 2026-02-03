"""LabelCoc - Video Annotation Tool

Main entry point for the application.
"""

import sys

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main():
    """Main application entry point."""
    # Create application
    app = QApplication(sys.argv)

    # Set application properties
    app.setApplicationName("LabelCoc")
    app.setApplicationVersion("0.1.0")
    app.setOrganizationName("LabelCoc")

    # Create and show main window
    window = MainWindow()
    window.show()

    # Run event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
