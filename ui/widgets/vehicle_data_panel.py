"""Vehicle data display panel with real-time line charts."""

import numpy as np
from PySide6.QtWidgets import QHBoxLayout, QLabel, QFrame, QWidget, QVBoxLayout
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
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
        self.all_steering_data = None
        self.all_throttle_data = None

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

        # Create 4 plot widgets in a row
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

        # 3. Steering plot
        self.steer_plot = self._create_plot(
            h_layout,
            "Steer",
            (-0.01, 0.01),  # curvature range
            color="#2196F3",  # Blue
        )

        # 4. Throttle plot
        self.throt_plot = self._create_plot(
            h_layout,
            "Throt",
            (0, 100),  # percentage range
            color="#F44336",  # Red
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

    def load_data(self, egomotion_df: pd.DataFrame, fps: float = 30.0):
        """Load and preprocess all egomotion data.

        Args:
            egomotion_df: DataFrame with all egomotion data
            fps: Frame rate for frame calculation
        """
        if egomotion_df is None or len(egomotion_df) == 0:
            self.clear_data()
            return

        self.total_frames = len(egomotion_df)

        # Precompute all values
        vx = egomotion_df['vx'].values
        vy = egomotion_df['vy'].values
        vz = egomotion_df['vz'].values
        self.all_speed_data = np.sqrt(vx**2 + vy**2 + vz**2)

        ax = egomotion_df['ax'].values
        ay = egomotion_df['ay'].values
        az = egomotion_df['az'].values
        self.all_acceleration_data = np.sqrt(ax**2 + ay**2 + az**2)

        self.all_steering_data = egomotion_df['curvature'].values

        forward_accel = ax
        self.all_throttle_data = np.clip((forward_accel + 3) * 20, 0, 100)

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
        steer_array = self.all_steering_data[start_frame:end_frame]
        throt_array = self.all_throttle_data[start_frame:end_frame]

        # Update plots
        self.speed_plot.setXRange(x_range[0], x_range[1], padding=0)
        self.speed_plot.curve.setData(x_data, speed_array)

        self.accel_plot.setXRange(x_range[0], x_range[1], padding=0)
        self.accel_plot.curve.setData(x_data, accel_array)

        self.steer_plot.setXRange(x_range[0], x_range[1], padding=0)
        self.steer_plot.curve.setData(x_data, steer_array)

        self.throt_plot.setXRange(x_range[0], x_range[1], padding=0)
        self.throt_plot.curve.setData(x_data, throt_array)

    def clear_data(self):
        """Clear all data displays."""
        self.all_speed_data = None
        self.all_acceleration_data = None
        self.all_steering_data = None
        self.all_throttle_data = None
        self.current_frame_number = 0
        self.total_frames = 0
        self.current_data = None

        # Clear plots
        self.speed_plot.curve.setData([], [])
        self.accel_plot.curve.setData([], [])
        self.steer_plot.curve.setData([], [])
        self.throt_plot.curve.setData([], [])
