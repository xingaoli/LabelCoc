# 轨迹投影功能 - 实现总结

## ✅ 已完成的核心功能

### 1. 轨迹投影核心模块 ✅

#### 文件结构
```
utils/
├── camera/
│   ├── base.py              # 相机基类
│   └── ftheta.py            # FTheta鱼眼相机模型
├── interpolation.py         # 时间插值（Cubic Spline + SLERP）
├── trajectory_projection.py # 坐标系转换和投影
└── data_loaders.py          # 真实数据加载
```

#### 坐标系转换流程
```
世界坐标系 → t0时刻自车坐标系 → 相机坐标系 → 像素坐标系
```

#### 数据加载
- ✅ Egomotion数据（从zip压缩的parquet文件）
- ✅ 相机内参（FTheta模型，5阶多项式）
- ✅ 相机外参（cam2ego变换）
- ✅ 视频文件（从zip提取并缓存）

### 2. Demo脚本 ✅

**文件**: [demo_trajectory_projection.py](demo_trajectory_projection.py)

```bash
python demo_trajectory_projection.py \
    --clip_id 0a0684be-9eb3-4431-a4e7-df826224c6be \
    --frame_number 300 \
    --future_duration 5.0 \
    --time_interval 0.1 \
    --camera front_wide \
    --output trajectory.png
```

**运行结果**:
- ✅ 成功加载真实数据
- ✅ 投影50个轨迹点，47个有效（94%）
- ✅ 生成2.2MB可视化图像
- ✅ 轨迹线渐变色（绿→红），带起点/终点/箭头标记

### 3. UI集成组件 ✅

#### DrawingLabel组件
**文件**: [ui/widgets/drawing_label.py](ui/widgets/drawing_label.py)

**功能**:
- ✅ 支持在背景图像上绘制叠加内容
- ✅ 轨迹线绘制（渐变色）
- ✅ 标记绘制（起点圆圈、终点星形、方向箭头）
- ✅ 自动缩放保持宽高比
- ✅ Antialiasing抗锯齿

**测试程序**: [test_drawing_label.py](test_drawing_label.py)
- ✅ 加载真实视频帧
- ✅ 绘制测试轨迹
- ✅ 交互式控制按钮

## 📊 实验结果

### 真实数据测试

**Clip ID**: 0a0684be-9eb3-4431-a4e7-df826224c6be

**轨迹投影结果**:
```
时间戳范围: -0.19s ~ 79.64s
Egomotion记录: 2402条
相机: 前视wide 120fov
分辨率: 1920x1080

未来轨迹: 5秒，0.1秒间隔（50个点）
有效投影: 47/50点（94%）
像素范围:
  X: [944.4, 953.9]  图像中心偏右
  Y: [525.9, 979.9]  从上方到下方
```

### 可视化效果

生成的图像 `test_trajectory.png` 显示：
- 背景图像：前视摄像头第300帧
- 轨迹线：从图像底部向上方延伸
- 颜色渐变：绿色（当前）→ 红色（5秒后）
- 标记清晰：起点圆圈、终点星形、方向箭头

## 🚀 下一步：集成到VideoPlayer

### 实施方案

#### 方案1: 最小侵入式集成（推荐）

**步骤**:

1. **在VideoPlayer中添加轨迹支持**
   ```python
   # 在 video_player.py 中添加
   from ui.widgets.drawing_label import DrawingLabel
   from utils.data_loaders import load_egomotion, load_camera_intrinsics, load_camera_extrinsics

   class VideoPlayer(QWidget):
       def __init__(self, parent=None):
           # 现有代码...

           # 替换为DrawingLabel
           self.video_label = DrawingLabel()

           # 轨迹投影支持
           self.trajectory_enabled = False
           self.egomotion_data = None
           self.camera_calib = {}

       def load_clip(self, clip_id, camera_name):
           # 现有加载逻辑...

           # 如果是前视相机，加载轨迹数据
           if camera_name in ['front_wide', 'front_narrow']:
               try:
                   self.egomotion_data = load_egomotion(clip_id)
                   self.camera_calib['intrinsics'] = load_camera_intrinsics(clip_id, camera_name)
                   self.camera_calib['extrinsics'] = load_camera_extrinsics(clip_id, camera_name)
               except:
                   pass  # 如果没有数据就跳过

       def set_trajectory_enabled(self, enabled):
           """启用/禁用轨迹显示"""
           self.trajectory_enabled = enabled
           self._update_display()  # 刷新显示

       def _update_display(self):
           """更新显示（添加轨迹绘制）"""
           # 现有代码：获取frame并转换为QPixmap
           # ...

           # 清除旧的叠加
           self.video_label.clear_overlays()

           # 计算并绘制轨迹
           if (self.trajectory_enabled and
               hasattr(self, 'camera_name') and
               self.camera_name in ['front_wide', 'front_narrow'] and
               self.egomotion_data is not None):

               trajectory = self._compute_and_project_trajectory()

               if trajectory is not None:
                   pixel_coords, valid_mask = trajectory
                   if valid_mask.sum() > 0:
                       self.video_label.add_trajectory(
                           pixel_coords[valid_mask],
                           config={
                               'start_color': (0, 255, 0),
                               'end_color': (255, 0, 0),
                               'line_width': 3,
                               'show_markers': True,
                           }
                       )

           # 设置pixmap（会触发重绘）
           self.video_label.set_pixmap(pixmap)
   ```

2. **在MultiCameraPlayer中添加控制**
   ```python
   # 在 multi_camera_player.py 中添加
   from PySide6.QtWidgets import QAction, QCheckBox

   class MultiCameraPlayer(QWidget):
       def __init__(self, parent=None):
           # 现有代码...

           # 轨迹控制
           self.setup_trajectory_ui()

       def setup_trajectory_ui(self):
           """设置轨迹投影UI"""
           # 添加菜单项
           trajectory_action = QAction("显示轨迹", self)
           trajectory_action.setCheckable(True)
           trajectory_action.triggered.connect(self._on_trajectory_toggled)

           # 添加到菜单（或工具栏）
           # 例如：self.menu_bar.addAction(trajectory_action)

       def _on_trajectory_toggled(self, enabled):
           """轨迹开关切换"""
           # 通知所有VideoPlayer
           for player in self.video_players.values():
               if hasattr(player, 'set_trajectory_enabled'):
                   player.set_trajectory_enabled(enabled)

       def load_clip(self, clip_id):
           """加载clip（修改现有方法）"""
           # 现有逻辑...

           # 加载轨迹数据到所有VideoPlayer
           for camera_name, player in self.video_players.items():
               if hasattr(player, 'load_clip_with_trajectory'):
                   player.load_clip_with_trajectory(clip_id, camera_name)
   ```

#### 方案2: 快速测试方案

创建一个简单的测试函数，直接在现有VideoPlayer中添加轨迹：

```python
# 在video_player.py的VideoPlayer类中添加

def _add_trajectory_to_frame(self, frame_np, camera_name):
    """在帧上添加轨迹投影（用于测试）"""
    try:
        from utils.trajectory_projection import project_future_trajectory
        from utils.camera.ftheta import FThetaCamera
        from PySide6.QtGui import QImage, QPixmap
        import cv2

        # 加载数据（如果还没加载）
        if not hasattr(self, '_trajectory_data_loaded'):
            clip_id = "0a0684be-9eb3-4431-a4e7-df826224c6be"  # 从current_clip获取
            from utils.data_loaders import load_egomotion, load_camera_intrinsics, load_camera_extrinsics

            self._egomotion = load_egomotion(clip_id)
            self._camera_intrinsics = load_camera_intrinsics(clip_id, camera_name)
            self._camera_extrinsics = load_camera_extrinsics(clip_id, camera_name)
            self._ftheta_camera = FThetaCamera.from_numpy(self._camera_intrinsics)
            self._trajectory_data_loaded = True

        # 计算轨迹
        t0_timestamp = int(self.current_frame_number / 30.0 * 1_000_000)
        pixel_coords, valid_mask, _ = project_future_trajectory(
            egomotion_data=self._egomotion,
            t0_timestamp=t0_timestamp,
            future_duration=5.0,
            time_interval=0.1,
            camera_intrinsics=self._camera_intrinsics,
            camera_extrinsics=self._camera_extrinsics,
            ftheta_camera=self._ftheta_camera
        )

        # 绘制轨迹
        frame_with_trajectory = frame_np.copy()
        for i in range(len(pixel_coords) - 1):
            if valid_mask[i] and valid_mask[i+1]:
                p1 = tuple(pixel_coords[i].astype(int))
                p2 = tuple(pixel_coords[i+1].astype(int))
                # 渐变色
                t = i / len(pixel_coords)
                color = (int(255*t), int(255*(1-t)), 0)  # 红到绿
                cv2.line(frame_with_trajectory, p1, p2, color, 2)

        # 转换回QPixmap
        rgb_frame = cv2.cvtColor(frame_with_trajectory, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        qimg = QImage(rgb_frame.data, w, h, ch, QImage.Format_RGB888)
        return QPixmap.fromImage(qimg)

    except Exception as e:
        print(f"轨迹投影失败: {e}")
        return None  # 返回None表示使用原始帧
```

## 📝 实现步骤总结

### 已完成 ✅
1. ✅ 核心轨迹投影模块
2. ✅ 真实数据加载（zip/parquet）
3. ✅ FTheta相机模型
4. ✅ 时间插值（SLERP + Cubic Spline）
5. ✅ 坐标系转换链
6. ✅ Demo脚本和可视化
7. ✅ DrawingLabel组件

### 待实施 🚧
1. 🔄 修改VideoPlayer添加轨迹支持
2. 🔄 修改MultiCameraPlayer添加控制
3. 🔄 集成到主窗口UI

### 推荐实施顺序

#### 阶段1: 快速验证（1-2小时）
- 在VideoPlayer中添加`_add_trajectory_to_frame`方法
- 修改`_update_display`调用此方法
- 在现有MultiCameraPlayer中测试

#### 阶段2: DrawingLabel集成（2-3小时）
- 将VideoManager的QLabel替换为DrawingLabel
- 实现轨迹投影和绘制
- 添加开关控制

#### 阶段3: UI完善（1小时）
- 添加菜单/复选框控制
- 添加参数配置（轨迹时长、间隔等）
- 性能优化（缓存、延迟加载）

## 🔧 关键API

### 使用DrawingLabel

```python
from ui.widgets.drawing_label import DrawingLabel

# 创建
label = DrawingLabel()

# 设置背景图像
label.set_pixmap(qimage_pixmap)

# 添加轨迹
coords = np.array([[x1, y1], [x2, y2], ...], dtype=np.float32)
label.add_trajectory(coords, config={
    'start_color': (0, 255, 0),  # RGB
    'end_color': (255, 0, 0),
    'line_width': 3,
})

# 清除轨迹
label.clear_overlays()
```

### 轨迹投影API

```python
from utils.trajectory_projection import project_future_trajectory

pixel_coords, valid_mask, timestamps = project_future_trajectory(
    egomotion_data=egomotion_data,  # DataFrame
    t0_timestamp=t0_timestamp,      # 微秒
    future_duration=5.0,             # 秒
    time_interval=0.1,               # 秒
    camera_intrinsics=intrinsics,    # numpy array
    camera_extrinsics=extrinsics,    # dict
    ftheta_camera=ftheta_camera      # FThetaCamera实例
)
```

## 📚 相关文件

### 核心实现
- [utils/trajectory_projection.py](utils/trajectory_projection.py)
- [utils/camera/ftheta.py](utils/camera/ftheta.py)
- [utils/interpolation.py](utils/interpolation.py)
- [utils/data_loaders.py](utils/data_loaders.py)

### Demo和测试
- [demo_trajectory_projection.py](demo_trajectory_projection.py) - 完整demo
- [test_data_loading.py](test_data_loading.py) - 数据加载测试
- [test_drawing_label.py](test_drawing_label.py) - UI组件测试（GUI程序运行中）

### 文档
- [TRAJECTORY_PROJECTION_SUMMARY.md](TRAJECTORY_PROJECTION_SUMMARY.md) - 功能总结
- [TRAJECTORY_PROJECTION_README.md](TRAJECTORY_PROJECTION_README.md) - 使用文档
- [UI_INTEGRATION_PLAN.md](UI_INTEGRATION_PLAN.md) - UI集成计划

## 🎯 当前状态

- ✅ **核心功能**: 100%完成并验证
- ✅ **Demo验证**: 真实数据测试通过
- ✅ **UI组件**: DrawingLabel已实现并测试
- 🚧 **UI集成**: 待实施（已有详细方案）

需要我继续实施UI集成吗？我可以：
1. 修改现有的VideoPlayer添加轨迹支持
2. 集成DrawingLabel到MultiCameraPlayer
3. 添加UI控制（菜单/复选框）
4. 性能优化

请告诉我下一步想做什么！
