# UI集成计划 - 轨迹投影显示

## 目标
在视频播放时，在前视摄像头（wide/tele）图像上实时绘制未来轨迹投影

## 实现方案

### 方案概述
创建自定义的DrawingLabel组件，支持在视频帧上绘制轨迹，集成到MultiCameraPlayer中

## 实现步骤

### Phase 1: 创建DrawingLabel组件
**文件**: `ui/widgets/drawing_label.py`

创建支持绘制功能的QLabel子类：
```python
class DrawingLabel(QLabel):
    """支持在图像上绘制叠加内容的QLabel"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.overlay_items = []  # 存储要绘制的元素

    def set_pixmap(self, pixmap):
        """设置背景图像"""
        super().setPixmap(pixmap)
        self.update()  # 触发重绘

    def add_overlay(self, overlay_type, data):
        """
        添加叠加元素

        Args:
            overlay_type: 'trajectory' | 'points' | 'lines'
            data: 元素数据
        """
        self.overlay_items.append({'type': overlay_type, 'data': data})
        self.update()

    def clear_overlays(self):
        """清除所有叠加元素"""
        self.overlay_items = []
        self.update()

    def paintEvent(self, event):
        """重写paintEvent，先绘制背景图像，再绘制叠加元素"""
        painter = QPainter(self)

        # 1. 绘制背景图像
        if self.pixmap():
            painter.drawPixmap(self.rect(), self.pixmap(), self.pixmap().rect())

        # 2. 绘制叠加元素
        for item in self.overlay_items:
            if item['type'] == 'trajectory':
                self._draw_trajectory(painter, item['data'])
            elif item['type'] == 'points':
                self._draw_points(painter, item['data'])
            elif item['type'] == 'lines':
                self._draw_lines(painter, item['data'])
```

### Phase 2: 修改VideoPlayer
**文件**: `ui/widgets/video_player.py`

添加轨迹投影相关功能：
```python
class VideoPlayer(QWidget):
    def __init__(self, parent=None):
        # ...现有代码...

        # 新增：轨迹投影支持
        self.egomotion_data = None
        self.camera_intrinsics = {}
        self.camera_extrinsics = {}
        self.show_trajectory = False  # 是否显示轨迹
        self.trajectory_config = {
            'future_duration': 5.0,
            'time_interval': 0.1,
        }

        # 使用DrawingLabel替代普通QLabel
        self.video_label = DrawingLabel()

    def load_trajectory_data(self, clip_id):
        """加载轨迹投影所需的数据"""
        from utils.data_loaders import (
            load_egomotion,
            load_camera_intrinsics,
            load_camera_extrinsics
        )

        # 加载egomotion
        self.egomotion_data = load_egomotion(clip_id)

        # 加载前视wide和tele的标定数据
        try:
            self.camera_intrinsics['front_wide'] = load_camera_intrinsics(clip_id, 'front_wide')
            self.camera_extrinsics['front_wide'] = load_camera_extrinsics(clip_id, 'front_wide')
        except:
            pass  # 如果不存在就跳过

        try:
            self.camera_intrinsics['front_narrow'] = load_camera_intrinsics(clip_id, 'front_narrow')
            self.camera_extrinsics['front_narrow'] = load_camera_extrinsics(clip_id, 'front_narrow')
        except:
            pass

    def _compute_trajectory(self, camera_name):
        """计算当前帧的轨迹投影"""
        if not self.show_trajectory or self.egomotion_data is None:
            return None

        if camera_name not in ['front_wide', 'front_narrow']:
            return None

        if camera_name not in self.camera_intrinsics:
            return None

        from utils.trajectory_projection import project_future_trajectory
        from utils.camera.ftheta import FThetaCamera

        # 计算t0时间戳
        fps = self.video_manager.fps if self.video_manager.fps > 0 else 30.0
        t0_timestamp = int(self.current_frame_number / fps * 1_000_000)

        # 投影轨迹
        ftheta_camera = FThetaCamera.from_numpy(self.camera_intrinsics[camera_name])
        pixel_coords, valid_mask, _ = project_future_trajectory(
            egomotion_data=self.egomotion_data.values,  # DataFrame转numpy
            t0_timestamp=t0_timestamp,
            future_duration=self.trajectory_config['future_duration'],
            time_interval=self.trajectory_config['time_interval'],
            camera_intrinsics=self.camera_intrinsics[camera_name],
            camera_extrinsics=self.camera_extrinsics[camera_name],
            ftheta_camera=ftheta_camera
        )

        return pixel_coords, valid_mask

    def _update_display(self):
        """更新视频显示（修改现有方法）"""
        # ...现有代码获取frame...

        # 转换为QPixmap
        # ...现有代码...

        # 清除旧的叠加
        self.video_label.clear_overlays()

        # 计算并绘制轨迹（如果当前是前视相机）
        if hasattr(self, 'current_camera') and self.current_camera in ['front_wide', 'front_narrow']:
            trajectory = self._compute_trajectory(self.current_camera)
            if trajectory is not None:
                pixel_coords, valid_mask = trajectory
                if valid_mask.sum() > 0:
                    self.video_label.add_overlay('trajectory', {
                        'coords': pixel_coords[valid_mask],
                        'config': self.trajectory_config
                    })

        # 设置新的pixmap（会触发重绘）
        self.video_label.set_pixmap(pixmap)
```

### Phase 3: 修改MultiCameraPlayer
**文件**: `ui/widgets/multi_camera_player.py`

为前视摄像头视图添加轨迹投影：
```python
class MultiCameraPlayer(QWidget):
    def __init__(self, parent=None):
        # ...现有代码...

        # 轨迹投影开关
        self.trajectory_enabled = False
        self.trajectory_menu_action = None

    def setup_trajectory_ui(self):
        """设置轨迹投影UI控制"""
        # 添加菜单或按钮控制轨迹显示
        self.trajectory_menu_action = QAction("显示轨迹", self)
        self.trajectory_menu_action.setCheckable(True)
        self.trajectory_menu_action.triggered.connect(self._toggle_trajectory)
        # 添加到菜单栏或工具栏

    def _toggle_trajectory(self, enabled):
        """切换轨迹显示"""
        self.trajectory_enabled = enabled

        # 通知所有VideoPlayer更新
        for player in self.video_players.values():
            if hasattr(player, 'show_trajectory'):
                player.show_trajectory = enabled

        # 刷新当前显示
        self.refresh_display()

    def load_clip_with_trajectory(self, clip_id):
        """加载clip并准备轨迹数据"""
        # 加载视频（现有逻辑）
        self.load_clip(clip_id)

        # 加载轨迹数据到各个VideoPlayer
        for camera_name, player in self.video_players.items():
            if hasattr(player, 'load_trajectory_data'):
                player.load_trajectory_data(clip_id)
```

### Phase 4: 性能优化

**优化策略：**
1. **缓存FTheta相机实例** - 避免重复初始化
2. **延迟加载标定数据** - 只在需要时加载
3. **降低更新频率** - 播放时每N帧更新一次轨迹
4. **后台计算** - 使用QThread在后台计算轨迹投影

```python
# 在VideoPlayer中添加
class TrajectoryWorker(QThread):
    """后台计算轨迹投影"""
    trajectory_ready = Signal(object)  # 发送轨迹数据

    def __init__(self, ...):
        super().__init__()
        self.request = None

    def run(self):
        # 计算轨迹投影
        result = self._compute_trajectory()
        self.trajectory_ready.emit(result)
```

### Phase 5: UI控制

添加轨迹参数控制面板：
```python
class TrajectoryControlPanel(QWidget):
    """轨迹投影控制面板"""

    def __init__(self, parent=None):
        super().__init__(parent)

        # 控件
        self.duration_spinbox = QDoubleSpinBox()  # 未来时长
        self.interval_spinbox = QDoubleSpinBox()  # 时间间隔
        self.enable_checkbox = QCheckBox("显示轨迹")

        # 信号
        self.config_changed = Signal(dict)
```

## 文件修改清单

### 新建文件
- [ui/widgets/drawing_label.py](ui/widgets/drawing_label.py) - 自定义绘制标签

### 修改文件
- [ui/widgets/video_player.py](ui/widgets/video_player.py) - 添加轨迹投影功能
- [ui/widgets/multi_camera_player.py](ui/widgets/multi_camera_player.py) - 集成轨迹控制
- [ui/main_window.py](ui/main_window.py) - 添加轨迹控制菜单/面板

## 绘制样式

轨迹线样式：
- 渐变色：绿色（起点）→红色（终点）
- 线宽：3像素
- 透明度：80%
- 起点：绿色圆圈标记（半径10像素）
- 终点：红色星形标记（大小15像素）
- 方向箭头：黄色箭头指示方向

## 验证步骤

1. 加载测试clip
2. 切换到前视wide视图
3. 启用轨迹显示
4. 逐帧播放，观察轨迹是否正确更新
5. 切换到前视tele视图，验证轨迹也正确显示
6. 测试性能：播放是否流畅

## 后续改进

- [ ] 添加轨迹样式自定义（颜色、线宽等）
- [ ] 支持多个相机的轨迹同时显示
- [ ] 添加轨迹预测算法（恒速、卡尔曼滤波等）
- [ ] 支持历史轨迹显示
- [ ] 性能监控和优化
