"""Video utility functions."""

import cv2


def get_video_info(video_path: str) -> dict:
    """Get video information using OpenCV.

    Args:
        video_path: Path to video file

    Returns:
        Dictionary with video info (fps, frame_count, width, height, duration)
    """
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        return {}

    info = {
        "fps": cap.get(cv2.CAP_PROP_FPS),
        "frame_count": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
    }

    cap.release()

    # Calculate duration
    if info["fps"] > 0:
        info["duration"] = info["frame_count"] / info["fps"]
    else:
        info["duration"] = 0.0

    return info


def format_timestamp(seconds: float) -> str:
    """Format timestamp as HH:MM:SS.mmm

    Args:
        seconds: Timestamp in seconds

    Returns:
        Formatted timestamp string
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"
