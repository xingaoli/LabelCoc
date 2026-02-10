#!/usr/bin/env python3
"""Test script for image sequence loading."""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.dataset_scanner import DatasetScanner
from core.image_sequence_manager import ImageSequenceManager
from models.video import Video


def test_image_sequence_loading():
    """Test that image sequences can be loaded correctly."""
    print("=" * 60)
    print("Testing Image Sequence Loading")
    print("=" * 60)

    # Test dataset scanner
    dataset_path = Path('/home/xingao/data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar')
    if not dataset_path.exists():
        print(f"Dataset path not found: {dataset_path}")
        return False

    scanner = DatasetScanner(str(dataset_path))

    # Test get_available_cameras
    cameras = scanner.get_available_cameras()
    print(f"\nAvailable cameras ({len(cameras)}):")
    for camera in sorted(cameras):
        print(f"  - {camera}")

    # Test scanning
    videos = scanner.scan_all()
    print(f"\nTotal videos found: {len(videos)}")

    if not videos:
        print("ERROR: No videos found!")
        return False

    # Test first few videos
    print(f"\nTesting first 3 videos:")
    for i, video in enumerate(videos[:3]):
        print(f"\n[{i+1}] Video: {video}")
        print(f"    UUID: {video.uuid}")
        print(f"    Camera: {video.camera_name}")
        print(f"    Frame dir: {video.frame_dir}")

        # Test image sequence manager
        manager = ImageSequenceManager()
        if manager.load_video(video):
            print(f"    Total frames: {manager.total_frames}")
            print(f"    FPS: {manager.fps}")

            # Test getting frames
            frame_0 = manager.get_frame(0)
            frame_last = manager.get_frame(manager.total_frames - 1)

            if frame_0 is not None and frame_last is not None:
                print(f"    Frame 0 shape: {frame_0.shape}")
                print(f"    Frame {manager.total_frames-1} shape: {frame_last.shape}")
                print(f"    Status: OK")
            else:
                print(f"    Status: FAILED - Could not read frames")
                return False
        else:
            print(f"    Status: FAILED - Could not load video")
            return False

    print("\n" + "=" * 60)
    print("All tests passed!")
    print("=" * 60)
    return True


def test_ui_imports():
    """Test that UI components can be imported."""
    print("\n" + "=" * 60)
    print("Testing UI Imports")
    print("=" * 60)

    try:
        from ui.widgets.multi_camera_player import MultiCameraPlayer
        print("MultiCameraPlayer: OK")

        from ui.main_window import MainWindow
        print("MainWindow: OK")

        print("\nAll UI imports successful!")
        return True
    except Exception as e:
        print(f"\nERROR: Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = True

    # Test image sequence loading
    if not test_image_sequence_loading():
        success = False

    # Test UI imports
    if not test_ui_imports():
        success = False

    sys.exit(0 if success else 1)
