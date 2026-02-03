"""Detailed search test."""

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from ui.main_window import MainWindow

print("=" * 60)
print("Detailed Search Test")
print("=" * 60)

app = QApplication(sys.argv)
window = MainWindow()
window.show()

print("\n✓ Application launched")
print(f"  Total cameras: {window.video_list.tree.topLevelItemCount()}")

# Get a specific UUID to test
first_camera = window.video_list.tree.topLevelItem(0)
first_video = first_camera.child(0)
video_obj = first_video.data(0, 0x0100)  # UserRole
full_uuid = video_obj.uuid
short_uuid = full_uuid[:8]

print(f"\n[Test] Searching for: {short_uuid}")
print(f"  Full UUID: {full_uuid}")

# Perform search
window.video_list.search_box.setText(short_uuid)

# Let UI update
from PySide6.QtCore import QEventLoop
loop = QEventLoop()
QTimer.singleShot(100, loop.quit)
loop.exec()

# Count visible videos
visible_videos = 0
visible_cameras = 0

for i in range(window.video_list.tree.topLevelItemCount()):
    camera_item = window.video_list.tree.topLevelItem(i)
    if not camera_item.isHidden():
        visible_cameras += 1
        for j in range(camera_item.childCount()):
            if not camera_item.child(j).isHidden():
                visible_videos += 1
        print(f"  ✓ {camera_item.text(0)}: visible")

print(f"\nResult:")
print(f"  Visible cameras: {visible_cameras}")
print(f"  Visible videos: {visible_videos}")

# Verify the exact video is found
found = False
for i in range(window.video_list.tree.topLevelItemCount()):
    camera_item = window.video_list.tree.topLevelItem(i)
    if not camera_item.isHidden():
        for j in range(camera_item.childCount()):
            video_item = camera_item.child(j)
            if not video_item.isHidden():
                video = video_item.data(0, 0x0100)
                if video.uuid == full_uuid:
                    found = True
                    print(f"  ✓ Target video found and visible")
                    break

if not found:
    print(f"  ✗ Target video NOT found!")

print("\n" + "=" * 60)

# Close after 2 seconds
QTimer.singleShot(2000, app.quit)
app.exec()
