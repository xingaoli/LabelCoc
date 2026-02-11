"""Vehicle data display panel with real-time line charts."""

import numpy as np
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget, QVBoxLayout
import pyqtgraph as pg
import pandas as pd


class VehicleDataPanel(QWidget):
    """Panel displaying vehicle telemetry data as real-time line charts."""

    def __init__(self, parent=None):
        """Initialize vehicle data panel."""
        super().__init__(parent)

        self.current_data = None
        self.max_points = 200  # Display last 200 frames

        # Preprocessed data storage (all frames)
        self.all_speed_data = None
        self.all_acceleration_data = None
        self.all_yaw_rate_data = None

        self.current_frame_number = 0
        self.total_frames = 0

        self._init_ui()

    def _init_ui(self):
        """Initialize UI components."""
        # Disable pyqtgraph's auto-range for better performance
        pg.setConfigOptions(antialias=True)

        layout = QVBoxLayout()

        # Title
        title = QLabel("<b>Vehicle Telemetry</b>")
        title.setStyleSheet("font-size: 12px;")
        layout.addWidget(title)

        # Create 3 plot widgets in a row
        h_layout = QHBoxLayout()
        h_layout.setSpacing(8)

        # 1. Speed plot
        self.speed_plot = self._create_plot(
            h_layout,
            "Speed",
            (0, 50),  # km/h range
            color="#4CAF50",  # Green
        )

        # 2. Acceleration plot
        self.accel_plot = self._create_plot(
            h_layout,
            "Accel",
            (-5, 10),  # m/s² range
            color="#FF9800",  # Orange
        )

        # 3. Yaw Rate plot
        self.yaw_rate_plot = self._create_plot(
            h_layout,
            "Yaw Rate",
            (-0.5, 0.5),  # yaw_rate range in rad/s
            color="#2196F3",  # Blue
        )

        layout.addLayout(h_layout)
        self.setLayout(layout)

    def _create_plot(self, layout: QHBoxLayout, title: str, y_range: tuple, color: str):
        """Create a plot widget.

        Args:
            layout: Layout to add to
            title: Plot title
            y_range: Y-axis range (min, max)
            color: Line color

        Returns:
            PlotWidget
        """
        # Create plot widget
        plot_widget = pg.PlotWidget()
        plot_widget.setBackground('w')  # White background
        plot_widget.setMinimumSize(150, 100)
        plot_widget.setMaximumSize(250, 140)

        # Configure axes
        plot_widget.setYRange(y_range[0], y_range[1], padding=0.1)

        # Show and style axes
        plot_widget.showAxis('left')
        plot_widget.showAxis('bottom')

        # Configure axis style
        left_axis = plot_widget.getAxis('left')
        left_axis.setPen(pg.mkPen(color='#666', width=1))
        left_axis.setTextPen(pg.mkPen(color='#666'))

        bottom_axis = plot_widget.getAxis('bottom')
        bottom_axis.setPen(pg.mkPen(color='#666', width=1))
        bottom_axis.setTextPen(pg.mkPen(color='#666'))

        # Add title
        plot_widget.setTitle(title, color='k', size='10pt')

        # Create curve
        pen = pg.mkPen(color=color, width=2)
        curve = plot_widget.plot(pen=pen)

        # Store curve reference and y_range
        plot_widget.curve = curve
        plot_widget.y_range = y_range

        layout.addWidget(plot_widget)

        return plot_widget

    def load_data(self, data_source):
        """Load and preprocess all data from either smooth_data dict or egomotion DataFrame.

        Args:
            data_source: Either smooth_data dict with 'speed', 'acceleration', 'yaw_rate' lists
                       or pandas DataFrame with egomotion columns
        """
        if data_source is None:
            self.clear_data()
            return

        # Detect data type and process accordingly
        if isinstance(data_source, dict):
            # smooth_data from meta-action JSON
            smooth_data = data_source
            if not smooth_data:
                self.clear_data()
                return

            self.total_frames = len(smooth_data.get('speed', []))
            self.all_speed_data = np.array(smooth_data.get('speed', []))
            self.all_acceleration_data = np.array(smooth_data.get('acceleration', []))
            self.all_yaw_rate_data = np.array(smooth_data.get('yaw_rate', []))

        else:
            # egomotion DataFrame (for trajectory projection and other features)
            import pandas as pd
            df = data_source
            if len(df) == 0:
                self.clear_data()
                return

            self.total_frames = len(df)

            # Precompute all values
            # Speed: only x and y components (horizontal velocity), ignoring z (vertical)
            vx = df['vx'].values
            vy = df['vy'].values
            self.all_speed_data = np.sqrt(vx**2 + vy**2)

            # Acceleration: only ax (longitudinal acceleration)
            self.all_acceleration_data = df['ax'].values

            # Yaw rate: use curvature as fallback for egomotion data
            self.all_yaw_rate_data = df['curvature'].values

        # Reset to frame 0
        self.current_frame_number = 0

    def set_frame(self, frame_number: int):
        """Update display for a specific frame.

        Args:
            frame_number: Target frame number (0-indexed)
        """
        if self.all_speed_data is None:
            return

        # Clamp frame number
        self.current_frame_number = max(0, min(frame_number, self.total_frames - 1))

        # Get data up to current frame
        end_frame = self.current_frame_number + 1

        # Determine the window of frames to display
        if end_frame <= self.max_points:
            # Display all frames from 0 to current
            start_frame = 0
            x_data = np.arange(end_frame)
            x_range = (0, max(self.max_points, end_frame))
        else:
            # Display last max_points frames
            start_frame = end_frame - self.max_points
            x_data = np.arange(self.max_points)
            x_range = (0, self.max_points)

        # Extract data slices
        speed_array = self.all_speed_data[start_frame:end_frame]
        accel_array = self.all_acceleration_data[start_frame:end_frame]
        yaw_rate_array = self.all_yaw_rate_data[start_frame:end_frame]

        # Update plots
        self.speed_plot.setXRange(x_range[0], x_range[1], padding=0)
        self.speed_plot.curve.setData(x_data, speed_array)

        self.accel_plot.setXRange(x_range[0], x_range[1], padding=0)
        self.accel_plot.curve.setData(x_data, accel_array)

        self.yaw_rate_plot.setXRange(x_range[0], x_range[1], padding=0)
        self.yaw_rate_plot.curve.setData(x_data, yaw_rate_array)

    def clear_data(self):
        """Clear all data displays."""
        self.all_speed_data = None
        self.all_acceleration_data = None
        self.all_yaw_rate_data = None
        self.current_frame_number = 0
        self.total_frames = 0
        self.current_data = None

        # Clear plots
        self.speed_plot.curve.setData([], [])
        self.accel_plot.curve.setData([], [])
        self.yaw_rate_plot.curve.setData([], [])
