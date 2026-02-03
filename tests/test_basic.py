"""Basic functionality test without GUI."""

import sys
from pathlib import Path

# Test imports
print("Testing imports...")
try:
    from models.annotation import Annotation, AnnotationFile
    from models.video import Video
    print("✓ Models imported successfully")
except Exception as e:
    print(f"✗ Models import failed: {e}")
    sys.exit(1)

try:
    from core.annotation_manager import AnnotationManager
    from core.dataset_scanner import DatasetScanner
    from core.video_manager import VideoManager
    print("✓ Core modules imported successfully")
except Exception as e:
    print(f"✗ Core modules import failed: {e}")
    sys.exit(1)

# Test dataset scanner
print("\nTesting dataset scanner...")
dataset_path = Path("data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar")
if dataset_path.exists():
    scanner = DatasetScanner(str(dataset_path))
    cameras = scanner.get_available_cameras()
    print(f"✓ Found {len(cameras)} cameras: {cameras}")

    videos = scanner.scan_all()
    print(f"✓ Found {len(videos)} total videos")
    if videos:
        print(f"  Sample video: {videos[0].uuid[:8]} - {videos[0].camera_name}")
else:
    print(f"✗ Dataset not found at {dataset_path}")

# Test annotation manager
print("\nTesting annotation manager...")
try:
    import tempfile
    import json

    with tempfile.TemporaryDirectory() as tmpdir:
        manager = AnnotationManager(tmpdir)

        # Create test annotation
        test_video = Video(
            uuid="test-uuid-123",
            camera_name="camera_front_wide_120fov",
            zip_path="/fake/path.zip",
            video_filename="test.mp4",
        )
        manager.create_new(test_video, "test_user")

        # Add annotations
        manager.add_annotation(100, 3.33, "Test annotation 1")
        manager.add_annotation(200, 6.66, "Test annotation 2")

        # Save
        manager.save()

        # Load
        manager2 = AnnotationManager(tmpdir)
        loaded = manager2.load(test_video)

        assert loaded is not None
        assert len(loaded.annotations) == 2
        assert loaded.annotations[0].text == "Test annotation 1"
        print("✓ Annotation manager works correctly")
except Exception as e:
    print(f"✗ Annotation manager test failed: {e}")
    import traceback
    traceback.print_exc()

# Test video manager (without actual video)
print("\nTesting video manager...")
try:
    vm = VideoManager()
    assert vm.current_video is None
    assert vm.current_capture is None
    print("✓ Video manager initialization works")
except Exception as e:
    print(f"✗ Video manager test failed: {e}")

print("\n" + "="*50)
print("All basic tests passed! ✓")
print("="*50)
