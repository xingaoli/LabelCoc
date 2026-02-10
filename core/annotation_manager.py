"""Annotation manager for CRUD operations on annotations."""

import json
from pathlib import Path
from typing import Optional

from models.annotation import Annotation, AnnotationFile
from models.video import Video


class AnnotationManager:
    """Manages annotation file operations."""

    def __init__(self, labels_dir: str = None):
        """Initialize annotation manager.

        Args:
            labels_dir: Directory to store annotation files. If None, uses default from data_loaders
        """
        if labels_dir is None:
            from utils.data_loaders import LABELS_DIR
            labels_dir = str(LABELS_DIR / "coc")

        self.labels_dir = Path(labels_dir)
        self.labels_dir.mkdir(parents=True, exist_ok=True)
        self.current_file: Optional[AnnotationFile] = None

    def create_new(self, video: Video, annotator: str = "anonymous") -> AnnotationFile:
        """Create a new annotation file for a video.

        Args:
            video: Video object
            annotator: Username of annotator

        Returns:
            New AnnotationFile object
        """
        self.current_file = AnnotationFile(
            video_id=video.uuid,
            camera_name=video.camera_name,
            video_path=video.frame_dir,  # Use frame_dir instead of zip_path
            annotator=annotator,
        )
        return self.current_file

    def load(self, video: Video) -> Optional[AnnotationFile]:
        """Load annotation file for a video.

        Args:
            video: Video object

        Returns:
            AnnotationFile if exists, None otherwise
        """
        annotation_path = self.labels_dir / f"{video.uuid}.json"

        if not annotation_path.exists():
            return None

        try:
            with open(annotation_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.current_file = AnnotationFile.from_dict(data)
                return self.current_file
        except Exception as e:
            print(f"Error loading annotation: {e}")
            return None

    def save(self) -> bool:
        """Save current annotation file.

        Returns:
            True if saved successfully, False otherwise
        """
        if not self.current_file:
            return False

        try:
            annotation_path = self.labels_dir / f"{self.current_file.video_id}.json"
            with open(annotation_path, "w", encoding="utf-8") as f:
                json.dump(self.current_file.to_dict(), f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving annotation: {e}")
            return False

    def add_annotation(self, frame_number: int, timestamp: float, text: str) -> Annotation:
        """Add annotation to current file.

        Args:
            frame_number: Frame number
            timestamp: Timestamp in seconds
            text: Annotation text

        Returns:
            Created Annotation object
        """
        if not self.current_file:
            raise RuntimeError("No annotation file loaded. Call create_new() or load() first.")

        return self.current_file.add_annotation(frame_number, timestamp, text)

    def remove_annotation(self, frame_number: int) -> bool:
        """Remove annotation from current file.

        Args:
            frame_number: Frame number

        Returns:
            True if removed, False if not found
        """
        if not self.current_file:
            return False

        return self.current_file.remove_annotation(frame_number)

    def update_annotation(self, frame_number: int, text: str) -> bool:
        """Update annotation text.

        Args:
            frame_number: Frame number
            text: New annotation text

        Returns:
            True if updated, False if not found
        """
        if not self.current_file:
            return False

        annotation = self.current_file.get_annotation(frame_number)
        if annotation:
            annotation.text = text
            self.current_file.updated_at = annotation.created_at.now()
            return True
        return False

    def get_annotation(self, frame_number: int) -> Optional[Annotation]:
        """Get annotation by frame number.

        Args:
            frame_number: Frame number

        Returns:
            Annotation object or None
        """
        if not self.current_file:
            return None

        return self.current_file.get_annotation(frame_number)

    def get_all_annotations(self) -> list[Annotation]:
        """Get all annotations from current file.

        Returns:
            List of all annotations
        """
        if not self.current_file:
            return []

        return self.current_file.annotations

    def annotation_exists(self, video: Video) -> bool:
        """Check if annotation file exists for a video.

        Args:
            video: Video object

        Returns:
            True if annotation file exists
        """
        annotation_path = self.labels_dir / f"{video.uuid}.json"
        return annotation_path.exists()
