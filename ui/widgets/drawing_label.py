"""
支持在图像上绘制叠加内容的QLabel子类

用于在视频播放器上显示轨迹投影
"""

from PySide6.QtWidgets import QLabel
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QPainterPath, QPixmap, QImage
import numpy as np


class DrawingLabel(QLabel):
    """
    支持在图像上绘制叠加内容的QLabel

    功能：
    - 显示背景图像（通过set_pixmap）
    - 绘制轨迹线（带渐变色）
    - 绘制标记点（起点、终点、箭头等）
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.overlay_items = []  # 存储要绘制的元素
        self._background_pixmap = None

    def set_pixmap(self, pixmap):
        """设置背景图像"""
        self._background_pixmap = pixmap
        super().setPixmap(pixmap)
        self.update()  # 触发重绘

    def clear_overlays(self):
        """清除所有叠加元素"""
        self.overlay_items = []
        self.update()

    def add_trajectory(self, coords, config=None):
        """
        添加轨迹叠加元素

        Args:
            coords: 轨迹坐标 (N, 2) numpy数组
            config: 配置字典
                - start_color: 起点颜色 (R, G, B)
                - end_color: 终点颜色 (R, G, B)
                - line_width: 线宽（像素）
                - show_markers: 是否显示标记
        """
        if config is None:
            config = {
                'start_color': (0, 255, 0),  # 绿色
                'end_color': (255, 0, 0),    # 红色
                'line_width': 3,
                'show_markers': True,
            }

        self.overlay_items.append({
            'type': 'trajectory',
            'coords': coords,
            'config': config
        })
        self.update()

    def paintEvent(self, event):
        """
        重写paintEvent，先绘制背景图像，再绘制叠加元素

        Args:
            event: paint事件
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 保存缩放和偏移信息用于坐标转换
        self._scale_x = 1.0
        self._scale_y = 1.0
        self._offset_x = 0
        self._offset_y = 0

        # 1. 绘制背景图像
        if self._background_pixmap:
            # 缩放pixmap以填充label
            scaled_pixmap = self._background_pixmap.scaled(
                self.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )

            # 居中显示
            self._offset_x = (self.width() - scaled_pixmap.width()) // 2
            self._offset_y = (self.height() - scaled_pixmap.height()) // 2
            painter.drawPixmap(self._offset_x, self._offset_y, scaled_pixmap)

            # 计算缩放比例
            self._scale_x = scaled_pixmap.width() / self._background_pixmap.width()
            self._scale_y = scaled_pixmap.height() / self._background_pixmap.height()

        # 2. 绘制叠加元素
        for item in self.overlay_items:
            if item['type'] == 'trajectory':
                self._draw_trajectory(painter, item)

    def _draw_trajectory(self, painter, item):
        """
        绘制轨迹

        Args:
            painter: QPainter对象
            item: 轨迹数据字典
        """
        coords = item['coords']
        config = item['config']

        if len(coords) < 2:
            return

        # 生成渐变色
        colors = self._generate_gradient_colors(
            len(coords),
            config['start_color'],
            config['end_color']
        )

        # 绘制轨迹线段
        for i in range(len(coords) - 1):
            # 转换原始坐标到屏幕坐标
            x1, y1 = self._transform_coord(coords[i][0], coords[i][1])
            x2, y2 = self._transform_coord(coords[i+1][0], coords[i+1][1])

            if not self._is_point_visible_screen(x1, y1) or not self._is_point_visible_screen(x2, y2):
                continue

            p1 = QPointF(x1, y1)
            p2 = QPointF(x2, y2)

            # 设置颜色（带透明度）
            color = colors[i]
            pen = QPen(QColor(color[0], color[1], color[2], 200))
            pen.setWidth(config['line_width'])
            painter.setPen(pen)

            painter.drawLine(p1, p2)

        # 绘制标记（起点、终点、箭头等）
        if config.get('show_markers', True):
            self._draw_trajectory_markers(painter, coords, colors, config)

    def _draw_trajectory_markers(self, painter, coords, colors, config):
        """
        绘制轨迹标记

        Args:
            painter: QPainter对象
            coords: 轨迹坐标（原始图像坐标）
            colors: 颜色数组
            config: 配置字典
        """
        if len(coords) < 2:
            return

        # 起点（绿色圆圈）
        x0, y0 = self._transform_coord(coords[0][0], coords[0][1])
        if self._is_point_visible_screen(x0, y0):
            start_color = config['start_color']
            painter.setBrush(QBrush(QColor(start_color[0], start_color[1], start_color[2])))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(x0, y0), 8, 8)

        # 终点（红色星形）
        if len(coords) > 1:
            x_end, y_end = self._transform_coord(coords[-1][0], coords[-1][1])
            if self._is_point_visible_screen(x_end, y_end):
                end_color = config['end_color']
                painter.setBrush(QBrush(QColor(end_color[0], end_color[1], end_color[2])))
                painter.setPen(Qt.NoPen)
                self._draw_star(painter, x_end, y_end, 10)

        # 方向箭头（在轨迹中点）
        if len(coords) > 2:
            mid_idx = len(coords) // 2
            x_mid1, y_mid1 = self._transform_coord(coords[mid_idx][0], coords[mid_idx][1])
            x_mid2, y_mid2 = self._transform_coord(coords[mid_idx+1][0], coords[mid_idx+1][1])

            if self._is_point_visible_screen(x_mid1, y_mid1) and self._is_point_visible_screen(x_mid2, y_mid2):
                # 计算箭头方向（使用屏幕坐标）
                dx = x_mid2 - x_mid1
                dy = y_mid2 - y_mid1
                length = np.sqrt(dx*dx + dy*dy)

                if length > 0:
                    # 归一化并放大
                    arrow_length = 15
                    dx = (dx / length) * arrow_length
                    dy = (dy / length) * arrow_length

                    # 绘制箭头
                    painter.setBrush(QBrush(QColor(255, 255, 0)))  # 黄色
                    painter.setPen(QPen(QColor(0, 0, 0), 1))
                    self._draw_arrow(
                        painter,
                        x_mid1, y_mid1,
                        dx, dy,
                        8
                    )

    def _draw_star(self, painter, x, y, radius):
        """
        绘制星形

        Args:
            painter: QPainter对象
            x, y: 中心坐标
            radius: 外接圆半径
        """
        import math

        path = QPainterPath()
        points = 5
        angle = -math.pi / 2  # 从顶部开始

        for i in range(points * 2):
            r = radius if i % 2 == 0 else radius * 0.4
            a = angle + (i * math.pi / points)
            px = x + r * math.cos(a)
            py = y + r * math.sin(a)

            if i == 0:
                path.moveTo(px, py)
            else:
                path.lineTo(px, py)

        path.closeSubpath()
        painter.drawPath(path)

    def _draw_arrow(self, painter, x, y, dx, dy, size):
        """
        绘制箭头

        Args:
            painter: QPainter对象
            x, y: 箭头尖端坐标
            dx, dy: 方向向量
            size: 箭头大小
        """
        path = QPainterPath()

        # 箭头尖端
        path.moveTo(x, y)

        # 左翼
        angle = np.arctan2(dy, dx)
        left_angle = angle + np.pi * 0.85
        path.lineTo(
            x + size * np.cos(left_angle),
            y + size * np.sin(left_angle)
        )

        # 右翼
        right_angle = angle - np.pi * 0.85
        path.lineTo(
            x + size * np.cos(right_angle),
            y + size * np.sin(right_angle)
        )

        path.closeSubpath()
        painter.drawPath(path)

    def _generate_gradient_colors(self, num_points, start_color, end_color):
        """
        生成渐变颜色

        Args:
            num_points: 点的数量
            start_color: 起始颜色 (R, G, B)
            end_color: 结束颜色 (R, G, B)

        Returns:
            颜色数组 (N, 3)，范围[0, 255]
        """
        colors = []
        for i in range(num_points):
            t = i / (num_points - 1) if num_points > 1 else 0
            color = [
                int(start_color[0] + t * (end_color[0] - start_color[0])),
                int(start_color[1] + t * (end_color[1] - start_color[1])),
                int(start_color[2] + t * (end_color[2] - start_color[2]))
            ]
            colors.append(color)

        return colors

    def _is_point_visible(self, coord):
        """
        检查点是否在可见范围内

        Args:
            coord: 坐标 [x, y]

        Returns:
            是否可见
        """
        x, y = coord
        return 0 <= x < self.width() and 0 <= y < self.height()

    def _transform_coord(self, x, y):
        """
        将原始图像坐标转换为屏幕坐标

        Args:
            x, y: 原始图像坐标

        Returns:
            (screen_x, screen_y) 屏幕坐标
        """
        if not hasattr(self, '_scale_x'):
            return x, y
        screen_x = x * self._scale_x + self._offset_x
        screen_y = y * self._scale_y + self._offset_y
        return screen_x, screen_y

    def _is_point_visible_screen(self, x, y):
        """
        检查屏幕坐标点是否在可见范围内

        Args:
            x, y: 屏幕坐标

        Returns:
            是否可见
        """
        return 0 <= x < self.width() and 0 <= y < self.height()
