"""Video list widget with tree structure and search."""

from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QHeaderView,
    QLineEdit,
    QLabel,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from models.video import Video


class VideoList(QWidget):
    """Video selection widget with tree structure and search."""

    # Signals
    video_selected = Signal(object)  # Video object

    def __init__(self, parent=None):
        """Initialize video list."""
        super().__init__(parent)

        self.videos = []
        self.camera_items = {}  # camera_name -> QTreeWidgetItem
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
        self.tree.setHeaderLabels(["Video", "UUID"])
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
        """Build tree structure from videos."""
        self.tree.clear()
        self.camera_items.clear()
        self.video_items.clear()

        # Group videos by camera
        camera_groups = {}
        for video in self.videos:
            if video.camera_name not in camera_groups:
                camera_groups[video.camera_name] = []
            camera_groups[video.camera_name].append(video)

        # Sort cameras alphabetically
        for camera_name in sorted(camera_groups.keys()):
            # Create camera node
            camera_item = QTreeWidgetItem(self.tree)
            camera_item.setText(0, camera_name)
            camera_item.setText(1, f"{len(camera_groups[camera_name])} videos")

            # Store reference
            self.camera_items[camera_name] = camera_item

            # Add videos under camera
            videos = sorted(camera_groups[camera_name], key=lambda v: v.uuid)
            for video in videos:
                video_item = QTreeWidgetItem(camera_item)
                video_item.setText(0, f"{video.uuid[:8]}...")
                video_item.setText(1, video.uuid)
                video_item.setData(0, Qt.ItemDataRole.UserRole, video)

                # Store reference
                self.video_items[video.uuid] = video_item

        # Expand first camera by default
        if self.camera_items:
            first_camera = list(self.camera_items.keys())[0]
            self.tree.expandItem(self.camera_items[first_camera])

    def _update_info(self, showing_count=None):
        """Update info label.

        Args:
            showing_count: Number of videos currently showing (if filtered)
        """
        if showing_count is not None:
            self.info_label.setText(f"Showing {showing_count} / {len(self.videos)} videos")
        else:
            self.info_label.setText(f"{len(self.videos)} videos loaded")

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
        for camera_name, camera_item in self.camera_items.items():
            camera_visible = False
            camera_visible_count = 0

            # Check each video under this camera
            for i in range(camera_item.childCount()):
                video_item = camera_item.child(i)
                video: Video = video_item.data(0, Qt.ItemDataRole.UserRole)

                # Check if UUID matches
                if search_term in video.uuid.lower():
                    video_item.setHidden(False)
                    camera_visible = True
                    camera_visible_count += 1
                else:
                    video_item.setHidden(True)

            showing_count += camera_visible_count

            # Show camera only if it has visible children
            camera_item.setHidden(not camera_visible)
            if camera_visible:
                self.tree.expandItem(camera_item)

        self._update_info(showing_count)

    def _show_all_items(self):
        """Show all items in the tree."""
        for camera_item in self.camera_items.values():
            camera_item.setHidden(False)
            for i in range(camera_item.childCount()):
                video_item = camera_item.child(i)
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
        # If it's a camera item, toggle expand/collapse
        if item in self.camera_items.values():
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
