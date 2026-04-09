"""Video list widget with tree structure and search."""

from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QLineEdit,
    QLabel,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from models.video import Video


class VideoList(QWidget):
    """Video selection widget with tree structure grouped by chunk."""

    # Signals
    video_selected = Signal(object)  # Video object

    def __init__(self, parent=None):
        """Initialize video list."""
        super().__init__(parent)

        self.videos = []
        self.chunk_items = {}  # "chunk_XXXX" -> QTreeWidgetItem
        self.video_items = {}  # video.uuid -> QTreeWidgetItem

        self._init_ui()

    def _init_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout()

        # Title
        layout.addWidget(QLabel("<b>Videos</b>"))

        # Search box
        search_layout = QVBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search by UUID...")
        self.search_box.textChanged.connect(self._on_search_text_changed)
        search_layout.addWidget(self.search_box)
        layout.addLayout(search_layout)

        # Info label
        self.info_label = QLabel("Loading...")
        layout.addWidget(self.info_label)

        # Tree widget
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Chunk / Clip", "UUID"])
        self.tree.setColumnWidth(0, 200)
        self.tree.setColumnWidth(1, 100)
        self.tree.itemSelectionChanged.connect(self._on_selection_changed)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.tree)

        self.setLayout(layout)

    def load_videos(self, videos: list[Video]):
        """Load videos into the tree.

        Args:
            videos: List of Video objects
        """
        self.videos = videos
        self._build_tree()
        self._update_info()

    def _build_tree(self):
        """Build tree structure from videos, grouped by chunk."""
        self.tree.clear()
        self.chunk_items.clear()
        self.video_items.clear()

        # Group videos by chunk
        chunk_groups = {}
        for video in self.videos:
            chunk_key = f"chunk_{video.chunk_id:04d}"
            if chunk_key not in chunk_groups:
                chunk_groups[chunk_key] = []
            chunk_groups[chunk_key].append(video)

        # Sort chunks by ID
        for chunk_key in sorted(chunk_groups.keys()):
            # Create chunk node
            chunk_item = QTreeWidgetItem(self.tree)
            chunk_item.setText(0, chunk_key)
            chunk_item.setText(1, f"{len(chunk_groups[chunk_key])} clips")

            # Store reference
            self.chunk_items[chunk_key] = chunk_item

            # Add videos under chunk
            videos = sorted(chunk_groups[chunk_key], key=lambda v: v.uuid)
            for video in videos:
                video_item = QTreeWidgetItem(chunk_item)
                video_item.setText(0, f"{video.uuid[:8]}...")
                video_item.setText(1, video.uuid)
                video_item.setData(0, Qt.ItemDataRole.UserRole, video)

                # Store reference
                self.video_items[video.uuid] = video_item

        # Expand first chunk by default
        if self.chunk_items:
            first_chunk = list(self.chunk_items.keys())[0]
            self.tree.expandItem(self.chunk_items[first_chunk])

    def _update_info(self, showing_count=None):
        """Update info label.

        Args:
            showing_count: Number of videos currently showing (if filtered)
        """
        if showing_count is not None:
            self.info_label.setText(f"Showing {showing_count} / {len(self.videos)} clips")
        else:
            self.info_label.setText(f"{len(self.videos)} clips loaded")

    def _on_search_text_changed(self, text: str):
        """Handle search text change.

        Args:
            text: Search text
        """
        search_term = text.strip().lower()

        if not search_term:
            # Show all
            self._show_all_items()
            self._update_info()
            return

        # Filter items
        showing_count = 0
        for chunk_key, chunk_item in self.chunk_items.items():
            chunk_visible = False
            chunk_visible_count = 0

            # Check each video under this chunk
            for i in range(chunk_item.childCount()):
                video_item = chunk_item.child(i)
                video: Video = video_item.data(0, Qt.ItemDataRole.UserRole)

                # Check if UUID matches
                if search_term in video.uuid.lower():
                    video_item.setHidden(False)
                    chunk_visible = True
                    chunk_visible_count += 1
                else:
                    video_item.setHidden(True)

            showing_count += chunk_visible_count

            # Show chunk only if it has visible children
            chunk_item.setHidden(not chunk_visible)
            if chunk_visible:
                self.tree.expandItem(chunk_item)

        self._update_info(showing_count)

    def _show_all_items(self):
        """Show all items in the tree."""
        for chunk_item in self.chunk_items.values():
            chunk_item.setHidden(False)
            for i in range(chunk_item.childCount()):
                video_item = chunk_item.child(i)
                video_item.setHidden(False)

    def _on_selection_changed(self):
        """Handle tree selection change."""
        selected_items = self.tree.selectedItems()

        if not selected_items:
            return

        item = selected_items[0]

        # Get video data from item
        video: Video = item.data(0, Qt.ItemDataRole.UserRole)

        if video:
            self.video_selected.emit(video)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int):
        """Handle double click on item.

        Args:
            item: Clicked item
            column: Column index
        """
        # If it's a chunk item, toggle expand/collapse
        if item in self.chunk_items.values():
            if self.tree.isItemExpanded(item):
                self.tree.collapseItem(item)
            else:
                self.tree.expandItem(item)

    def current_video(self) -> Video:
        """Get currently selected video.

        Returns:
            Currently selected Video object, or None
        """
        selected_items = self.tree.selectedItems()
        if not selected_items:
            return None

        item = selected_items[0]
        return item.data(0, Qt.ItemDataRole.UserRole)

    def set_video(self, video: Video):
        """Set current video by UUID.

        Args:
            video: Video object to select
        """
        if video.uuid in self.video_items:
            item = self.video_items[video.uuid]
            self.tree.setCurrentItem(item)
            # Make sure parent is expanded
            parent = item.parent()
            if parent:
                self.tree.expandItem(parent)
