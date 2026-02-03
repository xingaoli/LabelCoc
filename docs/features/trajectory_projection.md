# 自车轨迹投影功能

**状态**: ✅ 已完成（核心功能 + UI集成）
**最后更新**: 2025-02-03

## 概述

本模块实现了将自车未来运动轨迹投影到前视摄像头图像上的功能，包括完整的坐标系转换链、时间插值、FTheta相机模型，以及UI集成。

## 功能特性

### ✅ 已实现

1. **核心轨迹投影**
   - 世界坐标系 → t0时刻自车坐标系 → 相机坐标系 → 像素坐标系
   - 支持任意时刻的轨迹插值查询
   - FTheta鱼眼相机模型支持

2. **时间插值**
   - 位置插值：三次样条插值 (Cubic Spline)
   - 旋转插值：球面线性插值 (SLERP)

3. **UI集成**
   - 在MultiCameraPlayer中集成轨迹显示
   - 复选框控制轨迹显示开关
   - 实时更新轨迹投影
   - 支持front_wide和front_tele前视相机

4. **数据加载**
   - 支持PhysicalAI数据集格式
   - 从zip/parquet加载egomotion和相机标定数据
   - 自动缓存视频文件

## 坐标系转换流程

```
世界坐标系 (World)
  ↓ [插值] get_interpolated_trajectory()
  ↓ [变换] 使用t0时刻位姿的逆
t0时刻自车坐标系 (Ego-t0)
  ↓ [变换] 使用cam2ego外参
相机坐标系 (Camera)
  ↓ [投影] 使用FTheta内参 ray2pixel
像素坐标系 (Pixel)
```

## 文件结构

```
LabelCoc/
├── utils/
│   ├── camera/
│   │   ├── base.py              # 相机基类
│   │   └── ftheta.py            # FTheta相机模型
│   ├── interpolation.py         # 时间插值（Cubic Spline + SLERP）
│   ├── trajectory_projection.py # 轨迹投影核心函数
│   └── data_loaders.py          # 数据加载（zip/parquet）
├── ui/widgets/
│   ├── drawing_label.py         # 支持轨迹叠加显示的QLabel
│   └── multi_camera_player.py   # 集成轨迹投影的多相机播放器
└── examples/
    └── demo_trajectory_projection.py  # 独立Demo脚本
```

## 使用方法

### UI界面使用

1. 启动应用：`python main.py`
2. 选择任意视频
3. 勾选 "Trajectory: Show" 复选框
4. 轨迹会自动显示在前视相机上

**显示效果**：
- 轨迹线：渐变色（绿色当前 → 红色5秒后）
- 起点：绿色圆圈
- 终点：红色星形
- 方向：黄色箭头

### Python API

```python
from utils.trajectory_projection import project_future_trajectory
from utils.data_loaders import load_egomotion, load_camera_intrinsics, load_camera_extrinsics
from utils.camera.ftheta import FThetaCamera

# 1. 加载数据
clip_id = "your-clip-id"
egomotion_data = load_egomotion(clip_id)
camera_intrinsics = load_camera_intrinsics(clip_id, 'camera_front_wide_120fov')
camera_extrinsics = load_camera_extrinsics(clip_id, 'camera_front_wide_120fov')
ftheta_camera = FThetaCamera.from_numpy(camera_intrinsics)

# 2. 计算轨迹投影
t0_timestamp = int(frame_number / fps * 1_000_000)  # 微秒
pixel_coords, valid_mask, timestamps = project_future_trajectory(
    egomotion_data=egomotion_data,
    t0_timestamp=t0_timestamp,
    future_duration=5.0,      # 未来5秒
    time_interval=0.1,        # 0.1秒间隔（共50个点）
    camera_intrinsics=camera_intrinsics,
    camera_extrinsics=camera_extrinsics,
    ftheta_camera=ftheta_camera
)

# 3. 使用投影结果
# pixel_coords: 像素坐标 (N, 2)
# valid_mask: 有效点掩码 (N,) - 在FOV内的点为True
# timestamps: 时间戳 (N,) 微秒
```

### Demo脚本

```bash
cd /home/xingao/code/LabelCoc
python examples/demo_trajectory_projection.py \
    --clip_id 0a0684be-9eb3-4431-a4e7-df826224c6be \
    --frame_number 300 \
    --future_duration 5.0 \
    --time_interval 0.1 \
    --camera front_wide \
    --output trajectory.png
```

## 技术细节

### FTheta相机模型

FTheta是鱼眼/广角镜头的多项式畸变模型：

```python
# 内参数组结构
[cx, cy, width, height, poly(6), is_bw_poly, linear_c, linear_d, linear_e]

# cx, cy: 光学中心（像素）
# width, height: 图像尺寸
# poly: 5/6阶多项式系数
# is_bw_poly: True表示bw_poly（像素→角度）
# linear_cde: 线性约束矩阵 A = [[c, d], [e, 1]]
```

### 数据格式

**Egomotion数据** (pandas DataFrame):
```
列: [timestamp, x, y, z, qx, qy, qz, qw, vx, vy, vz, ax, ay, az, curvature]
- timestamp: 微秒
- x, y, z: 位置（米）
- qx, qy, qz, qw: 四元数
- vx, vy, vz: 速度（米/秒）
- ax, ay, az: 加速度（米/秒²）
```

**相机外参** (dict):
```python
{
    'qx', 'qy', 'qz', 'qw': float,  # cam2ego旋转
    'x', 'y', 'z': float           # cam2ego平移（米）
}
```

### 依赖项

- torch (CPU版本)
- scipy (插值、旋转)
- numpy
- opencv-python
- pandas (数据处理)
- matplotlib (可视化)
- pyside6 (UI)

## 测试结果

使用真实数据测试（clip_id: 0a0684be-9eb3-4431-a4e7-df826224c6be）:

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

## 已知问题和限制

1. **只支持前视相机**
   - 仅在 front_wide 和 front_tele 上显示轨迹
   - 其他相机的轨迹投影意义不大

2. **数据依赖**
   - 需要完整的数据集（egomotion + 相机标定）
   - 缺少标定数据的clip无法显示轨迹

3. **性能**
   - 每帧重新计算轨迹投影
   - 视频播放时可能需要降低刷新率

## 参考资料

- 官方代码：`datasets_official_code/`
- FTheta模型文档：`datasets_official_code/camera_src/docs/ftheta.pdf`
