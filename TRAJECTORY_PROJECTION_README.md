# 自车轨迹投影功能

## 概述

本模块实现了将自车未来运动轨迹投影到前视摄像头图像上的功能。

## 坐标系转换流程

```
世界坐标系 (World Coordinate)
    ↓ 使用t0时刻位姿变换
t0时刻自车坐标系 (Ego-t0 Coordinate)
    ↓ 使用外参 cam2ego
相机坐标系 (Camera Coordinate)
    ↓ 使用内参 ray2pixel (FTheta模型)
像素坐标系 (Pixel Coordinate)
```

## 核心功能

### 1. 时间戳插值
- **位置插值**: 三次样条插值 (Cubic Spline)
- **旋转插值**: 球面线性插值 (SLERP)
- 支持任意时间戳的位姿查询

### 2. 坐标系转换
- 世界坐标系 → t0时刻自车坐标系
- 自车坐标系 → 相机坐标系
- 相机坐标系 → 像素坐标系

### 3. FTheta相机模型
- 支持鱼眼/广角镜头的畸变校正
- 多项式模型描述镜头畸变
- 前向/反向投影功能

## 文件结构

```
LabelCoc/
├── utils/
│   ├── camera/
│   │   ├── base.py              # 相机基类
│   │   └── ftheta.py            # FTheta相机模型
│   ├── interpolation.py         # 时间插值工具
│   ├── trajectory_projection.py # 轨迹投影核心函数
│   └── data_loaders.py          # 数据加载工具
└── demo_trajectory_projection.py # Demo脚本
```

## 使用方法

### 运行Demo

```bash
python demo_trajectory_projection.py \
    --clip_id <clip_id> \
    --frame_number 100 \
    --future_duration 5.0 \
    --time_interval 0.1 \
    --camera front_wide \
    --output trajectory_projection.png
```

### 参数说明

- `--clip_id`: 视频clip ID（必需）
- `--frame_number`: 起始帧号（默认: 100）
- `--future_duration`: 未来轨迹时长，秒（默认: 5.0）
- `--time_interval`: 轨迹点时间间隔，秒（默认: 0.1）
- `--camera`: 相机名称（默认: front_wide）
  - 可选值: front_wide, front_narrow, left, right, rear_left, rear_right
- `--output`: 输出图像文件名（默认: trajectory_projection.png）
- `--show`: 显示图像窗口（可选）

### Python API

```python
from utils.trajectory_projection import project_future_trajectory
from utils.data_loaders import load_egomotion, load_camera_intrinsics, load_camera_extrinsics

# 加载数据
egomotion_data = load_egomotion(clip_id)
camera_intrinsics = load_camera_intrinsics(clip_id, 'front_wide')
camera_extrinsics = load_camera_extrinsics(clip_id, 'front_wide')

# 计算t0时刻时间戳
t0_timestamp = int(frame_number / fps * 1_000_000)

# 投影轨迹
pixel_coords, valid_mask, future_timestamps = project_future_trajectory(
    egomotion_data=egomotion_data,
    t0_timestamp=t0_timestamp,
    future_duration=5.0,
    time_interval=0.1,
    camera_intrinsics=camera_intrinsics,
    camera_extrinsics=camera_extrinsics
)

# pixel_coords: 像素坐标 (N, 2)
# valid_mask: 有效点掩码 (N,)
# future_timestamps: 未来时间戳 (N,)
```

## 可视化说明

生成的图像包含：
- 背景图像：前视摄像头视频帧
- 轨迹线：渐变色曲线（绿色→红色）
- 起点：绿色圆圈标记
- 终点：红色星形标记
- 方向箭头：黄色箭头指示轨迹方向

## 数据格式要求

### Egomotion数据
```python
{
    'timestamp': int,  # 微秒
    'x', 'y', 'z': float,  # 位置（米）
    'qx', 'qy', 'qz', 'qw': float,  # 四元数
    'vx', 'vy', 'vz': float,  # 速度（米/秒）
    'ax', 'ay', 'az': float,  # 加速度（米/秒²）
    'curvature': float  # 曲率
}
```

### 相机内参（FTheta模型）
```python
[cx, cy, width, height, poly(6), is_bw_poly, linear_c, linear_d, linear_e]
# cx, cy: 光学中心
# width, height: 图像尺寸
# poly: 多项式系数（6个）
# is_bw_poly: 是否为反向多项式
# linear_cde: 线性约束矩阵
```

### 相机外参
```python
{
    'qx', 'qy', 'qz', 'qw': float,  # 四元数（cam2ego旋转）
    'x', 'y', 'z': float  # 位移（cam2ego平移）
}
```

## 实现细节

### 插值算法
- 使用 `scipy.interpolate.CubicSpline` 进行位置插值
- 使用 `scipy.spatial.transform.Slerp` 进行旋转插值
- 不允许外推，查询时间戳必须在数据范围内

### FTheta投影
- 使用多项式模型描述镜头畸变
- `bw_poly`: 像素距离 → 光线角度
- `fw_poly`: 光线角度 → 像素距离
- 线性约束矩阵 `A = [[c, d], [e, 1]]`

### 坐标系约定
- 相机坐标系遵循OpenCV约定：
  ```
     z (前)
    /
   o ------> x (右)
   |
   v y (下)
  ```

## 依赖项

- numpy
- scipy
- torch (可选，用于GPU加速)
- opencv-python
- matplotlib
- pandas

## 参考资料

- 官方代码：`datasets_official_code/`
- FTheta模型文档：`datasets_official_code/camera_src/docs/ftheta.pdf`

## 已知问题

1. 数据加载函数中的筛选逻辑需要根据实际数据格式调整
2. parquet文件中的列名可能与预期不符
3. 某些clip可能缺少相机标定数据

## 后续改进

- [ ] 集成到UI界面
- [ ] 支持多相机同时显示
- [ ] 添加轨迹预测算法（如恒速模型、卡尔曼滤波等）
- [ ] 支持历史轨迹显示
- [ ] 优化性能（批处理、GPU加速）
