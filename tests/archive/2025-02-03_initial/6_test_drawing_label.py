#!/usr/bin/env python3
"""
测试DrawingLabel组件的轨迹绘制功能
"""

import sys
import numpy as np
from PySide6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QHBoxLayout, QPushButton, QLabel
from PySide6.QtCore import Qt
import cv2

from ui.widgets.drawing_label import DrawingLabel


class TestDrawingWindow(QMainWindow):
    """测试DrawingLabel的窗口"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("DrawingLabel测试 - 轨迹投影显示")
        self.setGeometry(100, 100, 1200, 800)

        # 中央widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 布局
        layout = QVBoxLayout(central_widget)

        # DrawingLabel
        self.drawing_label = DrawingLabel()
        self.drawing_label.setMinimumSize(800, 600)
        self.drawing_label.setStyleSheet("background-color: black; border: 2px solid gray;")
        layout.addWidget(self.drawing_label)

        # 控制按钮
        control_layout = QHBoxLayout()

        self.load_image_btn = QPushButton("加载测试图像")
        self.load_image_btn.clicked.connect(self.load_test_image)
        control_layout.addWidget(self.load_image_btn)

        self.draw_trajectory_btn = QPushButton("绘制测试轨迹")
        self.draw_trajectory_btn.clicked.connect(self.draw_test_trajectory)
        control_layout.addWidget(self.draw_trajectory_btn)

        self.clear_btn = QPushButton("清除轨迹")
        self.clear_btn.clicked.connect(self.clear_trajectory)
        control_layout.addWidget(self.clear_btn)

        self.info_label = QLabel("点击按钮测试功能")
        control_layout.addWidget(self.info_label)

        control_layout.addStretch()
        layout.addLayout(control_layout)

        # 测试数据
        self.test_frame = None
        self.test_trajectory = None

    def load_test_image(self):
        """加载测试图像（使用视频的一帧）"""
        try:
            import tempfile
            from pathlib import Path
            from utils.data_loaders import find_video_file

            # 使用测试clip的视频
            clip_id = "0a0684be-9eb3-4431-a4e7-df826224c6be"
            video_path = find_video_file(clip_id, 'front_wide')

            if video_path and video_path.exists():
                # 读取第300帧
                cap = cv2.VideoCapture(str(video_path))
                cap.set(cv2.CAP_PROP_POS_FRAMES, 300)
                ret, frame = cap.read()
                cap.release()

                if ret:
                    # 保存测试帧
                    self.test_frame = frame

                    # 转换为QPixmap
                    from PySide6.QtGui import QImage, QPixmap
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    h, w, ch = rgb_frame.shape
                    qimg = QImage(rgb_frame.data, w, h, ch, QImage.Format_RGB888)
                    pixmap = QPixmap.fromImage(qimg)

                    self.drawing_label.set_pixmap(pixmap)
                    self.info_label.setText(f"已加载图像: {w}x{h}")
                    self.info_label.setStyleSheet("color: green;")
            else:
                self.info_label.setText("无法找到视频文件")
                self.info_label.setStyleSheet("color: red;")

        except Exception as e:
            self.info_label.setText(f"加载失败: {e}")
            self.info_label.setStyleSheet("color: red;")

    def draw_test_trajectory(self):
        """绘制测试轨迹"""
        if self.test_frame is None:
            self.info_label.setText("请先加载图像")
            self.info_label.setStyleSheet("color: orange;")
            return

        try:
            # 使用demo中计算好的轨迹数据
            # 从test_data_loading的结果，我们知道轨迹点的像素坐标范围
            # X: [942.0, 943.5], Y: [525.9, 809.1]
            # 我们可以模拟一条简单的轨迹

            # 创建一条从图像底部中心向上延伸的曲线轨迹
            w, h = self.test_frame.shape[1], self.test_frame.shape[0]
            center_x = w // 2

            # 模拟未来轨迹点（从下往上，向右弯曲）
            num_points = 50
            trajectory_coords = []

            for i in range(num_points):
                # x: 从中心向右偏移
                x = center_x + 50 * np.sin(i / num_points * np.pi)
                # y: 从底部向上
                y = h - 50 - (h - 100) * (i / num_points)

                trajectory_coords.append([x, y])

            trajectory_coords = np.array(trajectory_coords, dtype=np.float32)

            # 添加轨迹到DrawingLabel
            self.drawing_label.clear_overlays()
            self.drawing_label.add_trajectory(
                trajectory_coords,
                config={
                    'start_color': (0, 255, 0),  # 绿色
                    'end_color': (255, 0, 0),    # 红色
                    'line_width': 3,
                    'show_markers': True,
                }
            )

            self.info_label.setText(f"已绘制轨迹，包含 {num_points} 个点")
            self.info_label.setStyleSheet("color: green;")

        except Exception as e:
            self.info_label.setText(f"绘制失败: {e}")
            self.info_label.setStyleSheet("color: red;")

    def clear_trajectory(self):
        """清除轨迹"""
        self.drawing_label.clear_overlays()
        self.info_label.setText("轨迹已清除")
        self.info_label.setStyleSheet("color: black;")


def main():
    """主函数"""
    app = QApplication(sys.argv)

    window = TestDrawingWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    main()
