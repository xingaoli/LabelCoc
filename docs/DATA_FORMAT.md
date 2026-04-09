# 数据格式文档

## 原始数据集结构

```
{DATA_ROOT}/
├── camera/                          # 原始视频（H.265，打包为 zip）
│   ├── camera_front_wide_120fov/
│   │   ├── camera_front_wide_120fov.chunk_0000.zip   # 内含 {uuid}.mp4
│   │   └── camera_front_wide_120fov.chunk_0004.zip
│   ├── camera_front_tele_30fov/
│   ├── camera_cross_left_120fov/
│   ├── camera_cross_right_120fov/
│   ├── camera_rear_left_70fov/
│   ├── camera_rear_right_70fov/
│   └── camera_rear_tele_30fov/
├── labels/
│   ├── egomotion/                   # 原始 egomotion（变频率，非 10Hz 对齐）
│   │   └── egomotion.chunk_*.zip
│   ├── coc/                         # CoC 文本标注
│   └── meta_actions/                # Meta-Action 标注
├── calibration/
│   ├── camera_intrinsics/           # 相机内参 (parquet)
│   └── sensor_extrinsics/           # 传感器外参 (parquet)
├── clip_index.parquet               # clip 索引（clip_id → chunk, split, clip_is_valid）
├── features.csv                     # 特征元数据
└── metadata/                        # feature_presence 等元数据
```

## 缓存目录结构

按需解码后的数据存放在 `/tmp/labelcoc_cache/`，跨会话复用：

```
/tmp/labelcoc_cache/
├── samples/
│   └── {camera_name}/
│       └── {camera_name}.chunk_XXXX/
│           └── {uuid}/
│               ├── images/
│               │   ├── frame_000000.jpg    # 201 帧, 10Hz
│               │   ├── frame_000001.jpg    # JPEG 质量 50, BGR
│               │   └── frame_000200.jpg
│               └── anno/
│                   └── timestamps.parquet   # 实际解码时间戳
└── labels/
    ├── egomotion_corrected/
    │   └── egomotion.chunk_XXXX.zip      # 内含 {uuid}.egomotion.parquet
    ├── coc/                                # CoC 标注（用户创建）
    │   └── {uuid}.json
    ├── meta_actions/                       # Meta-Action 原始标注（只读）
    │   └── meta_actions.chunk_XXXX/
    │       └── {uuid}.meta_actions.json
    └── meta_actions_edit/                  # Meta-Action 编辑层（用户修改）
        └── meta_actions.chunk_XXXX/
            └── {uuid}.meta_actions.json
```

## 提取后的图像帧

**全局时间线**：`np.arange(0, 20.1e6, 1e5)` → 201 个时间戳（微秒），10Hz

| 属性 | 值 |
|------|-----|
| 帧率 | 10 Hz |
| 时长 | ~20 秒 |
| 总帧数 | 201 |
| 命名 | `frame_XXXXXX.jpg`（6 位零填充） |
| 格式 | JPEG，质量 50 |
| 色彩 | BGR（OpenCV 默认） |

## Egomotion 数据

### 提取后格式 (egomotion_corrected)

从原始 egomotion 插值到全局 10Hz 时间线，与相机帧完全对齐。

**存储位置**：`/tmp/labelcoc_cache/labels/egomotion_corrected/egomotion.chunk_XXXX.zip`

| 字段 | 类型 | 说明 |
|------|------|------|
| timestamp | int64 | 全局时间戳（微秒） |
| x, y, z | float64 | 位置（米） |
| qx, qy, qz, qw | float64 | 旋转四元数 |
| vx, vy, vz | float64 | 速度（米/秒） |
| ax, ay, az | float64 | 加速度（米/秒²） |
| curvature | float64 | 路径曲率（1/米） |

**特点**：直接帧索引访问，frame_index 0 ↔ frame_000000.jpg，无需插值。

### 原始格式 (labels/egomotion)

原始数据为变频率存储，由 `physical_ai_av` 库读取后通过 SLERP（旋转）+ 三次样条（平移）插值到全局时间线。

## 相机标定数据

从 `{DATA_ROOT}/calibration/` 读取，用于轨迹投影。

### camera_intrinsics

**索引**：`(clip_id, camera_name)`

| 字段 | 说明 |
|------|------|
| cx, cy | 主点坐标（像素） |
| width, height | 图像尺寸 |
| bw_poly_0~4 | FTheta 黑白响应多项式系数 |

### sensor_extrinsics

**索引**：`(clip_id, sensor_name)`

| 字段 | 说明 |
|------|------|
| qx, qy, qz, qw | 旋转四元数 (cam2ego) |
| x, y, z | 平移向量（米） |

## 标注数据

### CoC 标注

**路径**：`/tmp/labelcoc_cache/labels/coc/{uuid}.json`

```json
{
  "video_id": "25cd4769-...",
  "camera_name": "camera_front_wide_120fov",
  "video_path": "/tmp/labelcoc_cache/samples/...",
  "created_at": "2026-04-09T10:00:00",
  "annotator": "username",
  "annotations": [
    {
      "frame_number": 123,
      "timestamp": 12.3,
      "text": "车辆变道，减速让行",
      "created_at": "2026-04-09T10:05:00"
    }
  ]
}
```

### Meta-Action 标注

**路径**：
- 原始（只读）：`/tmp/labelcoc_cache/labels/meta_actions/meta_actions.chunk_XXXX/{uuid}.meta_actions.json`
- 编辑（可写）：`/tmp/labelcoc_cache/labels/meta_actions_edit/meta_actions.chunk_XXXX/{uuid}.meta_actions.json`

**读取优先级**：编辑层 > 原始层

```json
{
  "video_uuid": "25cd4769-...",
  "num_frames": 201,
  "num_keyframes": 14,
  "keyframes": [
    {
      "frame_index": 0,
      "timestamp_us": 0,
      "timestamp_sec": 0.0,
      "long_action": "Maintain speed",
      "lat_action": "Go straight",
      "speed": 6.764,
      "acceleration": 1.184,
      "yaw_rate": -0.0122
    }
  ],
  "action_statistics": {},
  "keyframe_indices": {},
  "smooth_data": {
    "timestamp_sec": [0.0, 0.1, 0.2, ...],
    "speed": [6.764, 6.812, 6.851, ...],
    "acceleration": [1.184, 1.102, 1.023, ...],
    "yaw_rate": [-0.0122, -0.0118, -0.0115, ...],
    "long_action": ["Maintain speed", "Maintain speed", ...],
    "lat_action": ["Go straight", "Go straight", ...]
  }
}
```

**动作分类**：

| 纵向 | 横向 |
|------|------|
| Maintain speed | Go straight |
| Gentle accelerate | Steer left |
| Gentle decelerate | Steer right |
| Strong accelerate | Sharp steer left |
| Strong decelerate | Sharp steer right |
| Stop | Reverse left |
| Reverse | Reverse right |

**编辑层特点**：`action_statistics` 和 `keyframe_indices` 为空对象 `{}`，只保留关键帧和 smooth_data。

## clip_index.parquet

| 字段 | 类型 | 说明 |
|------|------|------|
| clip_id (index) | str | clip UUID |
| chunk | int | chunk 编号 (0, 4, 8, ...) |
| split | str | 数据集划分 |
| clip_is_valid | bool | 是否为有效 clip |

应用只使用 `clip_is_valid == True` 且 chunk 对应的 `camera_front_wide_120fov.zip` 存在的 clip。

## 环境变量

```bash
# .env 文件
DATA_ROOT=/path/to/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar
```

- `DATA_ROOT`：原始数据集路径，用于读取视频、egomotion、标定数据
- 缓存固定在 `/tmp/labelcoc_cache/`，标注数据也存放在缓存目录下
