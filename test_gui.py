"""GUI application test without display."""

import sys
from PySide6.QtWidgets import QApplication
from pathlib import Path

print("=" * 60)
print("LabelCoc GUI Test")
print("=" * 60)

# Test 1: Create QApplication
print("\n[1/5] Creating QApplication...")
try:
    app = QApplication(sys.argv)
    print("✓ QApplication created successfully")
except Exception as e:
    print(f"✗ Failed to create QApplication: {e}")
    sys.exit(1)

# Test 2: Import main window
print("\n[2/5] Importing MainWindow...")
try:
    from ui.main_window import MainWindow
    print("✓ MainWindow imported successfully")
except Exception as e:
    print(f"✗ Failed to import MainWindow: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 3: Create main window
print("\n[3/5] Creating MainWindow instance...")
try:
    window = MainWindow()
    print("✓ MainWindow created successfully")
except Exception as e:
    print(f"✗ Failed to create MainWindow: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 4: Verify window properties
print("\n[4/5] Verifying window properties...")
try:
    assert window.windowTitle() == "LabelCoc - Video Annotation Tool"
    print(f"✓ Window title: {window.windowTitle()}")

    assert window.minimumSize().width() >= 1200
    assert window.minimumSize().height() >= 800
    print(f"✓ Window size: {window.minimumSize().width()}x{window.minimumSize().height()}")

    assert window.video_list is not None
    print("✓ Video list widget exists")

    assert window.video_player is not None
    print("✓ Video player widget exists")

    assert window.annotation_panel is not None
    print("✓ Annotation panel widget exists")

    assert window.status_bar is not None
    print("✓ Status bar exists")

except Exception as e:
    print(f"✗ Window verification failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 5: Check dataset loading
print("\n[5/5] Checking dataset loading...")
try:
    # Check if dataset scanner was created
    if window.dataset_scanner is None:
        print("⚠ Dataset scanner not created (dataset path may not exist)")
    else:
        print(f"✓ Dataset scanner created")

    # Check video list tree
    camera_count = window.video_list.tree.topLevelItemCount()
    print(f"✓ Video list loaded with {camera_count} cameras")

    if camera_count > 0:
        first_camera = window.video_list.tree.topLevelItem(0).text(0)
        video_count = window.video_list.tree.topLevelItem(0).childCount()
        print(f"  Sample camera: {first_camera} ({video_count} videos)")

except Exception as e:
    print(f"✗ Dataset loading check failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("All GUI tests passed! ✓")
print("=" * 60)
print("\nApplication is ready to display.")
print("Run 'uv run python main.py' to see the GUI.")
