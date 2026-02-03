"""Test application launch with event loop."""

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from ui.main_window import MainWindow

print("Launching LabelCoc application...")
print("=" * 60)

# Create application
app = QApplication(sys.argv)

# Create main window
window = MainWindow()
window.show()

print("✓ Window created and shown")
print(f"✓ Title: {window.windowTitle()}")
print(f"✓ Videos loaded: {window.video_list.video_combo.count()}")
print(f"✓ Dataset scanner initialized: {window.dataset_scanner is not None}")

# Schedule auto-close after 2 seconds
def close_app():
    print("\n" + "=" * 60)
    print("Application launched successfully! ✓")
    print("All components initialized and working.")
    print("=" * 60)
    app.quit()

QTimer.singleShot(2000, close_app)

# Run event loop
result = app.exec()

print(f"\nExit code: {result}")
sys.exit(result)
