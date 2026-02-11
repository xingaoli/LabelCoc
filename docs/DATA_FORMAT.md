# 数据格式文档

## 数据集结构

### 目录组织
```
{DATA_ROOT}/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar/
├── camera/                          # 相机数据（H265视频）
│   ├── camera_front_wide_120fov/    # 前视广角
│   ├── camera_front_tele_30fov/     # 前视长焦
│   ├── camera_rear_left_70fov/      # 后视左侧
│   ├── camera_rear_right_70fov/     # 后视右侧
│   ├── camera_cross_left_120fov/    # 交叉左侧
│   ├── camera_cross_right_120fov/   # 交叉右侧
│   └── [camera_name].chunk_*.zip    # 数据包
├── calibration/                     # 标定数据
│   ├── camera_intrinsics/           # 相机内参
│   └── sensor_extrinsics/           # 传感器外参
├── labels/                          # 原始标注
│   ├── egomotion_corrected/         # 校正后的egomotion数据
│   ├── coc/                         # CoC格式标注
│   └── meta_actions/                # Meta-Action标注
├── frames/                          # 预提取的图像序列
│   └── [camera_name].chunk_*/
│       └── [uuid]/
│           └── frame_XXXXXX.jpg     # 10Hz帧图像
├── clip_index.parquet              # 片段索引
└── features.csv                    # 特征文件
```

## 图像序列格式

### 预提取帧目录
从视频预提取的帧存储在 `frames/` 目录：

```
frames/
├── camera_front_wide_120fov.chunk_0000/
│   ├── 01d3588e-bca7-4a18-8e74-c6cfe9e996db/
│   │   ├── frame_000000.jpg
│   │   ├── frame_000001.jpg
│   │   ├── frame_000002.jpg
│   │   └── ...
│   └── 038678de-6307-4cd2-a3c9-5d64e1fb8862/
│       ├── frame_000000.jpg
│       └── ...
└── camera_cross_left_120fov.chunk_0000/
    └── ...
```

**格式说明**：
- 帧率：10Hz（每秒10帧）
- 命名：`frame_XXXXXX.jpg`（6位数字，从000000开始）
- 组织：按UUID分组，每个UUID一个独立目录

## Egomotion 数据格式

### egomotion_corrected/*.parquet
校正后的egomotion数据，已与相机帧时间对齐。

**字段说明**：
| 字段 | 类型 | 说明 |
|------|------|------|
| timestamp | int | 时间戳（微秒） |
| x, y, z | float | 位置（米） |
| qx, qy, qz, qw | float | 旋转四元数 |
| vx, vy, vz | float | 速度（米/秒） |
| ax, ay, az | float | 加速度（米/秒²） |
| curvature | float | 路径曲率（1/米） |

**文件格式**：
```
{DATA_ROOT}/labels/egomotion_corrected/
└── egomotion.chunk_*.zip
    └── {uuid}.egomotion.parquet
```

**特点**：
- 与相机帧完全对齐，直接索引访问
- 无需时间戳插值
- frame_index 0 对应 frame_000000.jpg

## 标注数据格式

### 目录结构
```
{DATA_ROOT}/labels/
├── coc/                         # CoC 文本标注
│   └── {uuid}.json
├── meta_actions/                # Meta-Action 标注（原始，只读）
│   └── meta_actions.chunk_*/
│       └── {uuid}.meta_actions.json
└── meta_actions_edit/           # Meta-Action 标注（编辑层，用户修改）
    └── meta_actions.chunk_*/
        └── {uuid}.meta_actions.json
```

### CoC 标注格式

**文件路径**：`{DATA_ROOT}/labels/coc/{uuid}.json`

```json
{
  "video_id": "01d3588e-bca7-4a18-8e74-c6cfe9e996db",
  "camera_name": "camera_front_wide_120fov",
  "video_path": "/path/to/frames/camera_front_wide_120fov.chunk_0000/01d3588e-bca7-4a18-8e74-c6cfe9e996db",
  "created_at": "2026-02-10T10:00:00",
  "updated_at": "2026-02-10T12:00:00",
  "annotator": "username",
  "annotations": [
    {
      "frame_number": 123,
      "timestamp": 12.3,
      "text": "车辆变道，注意到左侧有较快车辆接近",
      "created_at": "2026-02-10T10:05:00"
    },
    {
      "frame_number": 456,
      "timestamp": 45.6,
      "text": "行人穿越马路，减速等待",
      "created_at": "2026-02-10T10:10:00"
    }
  ]
}
```

**字段说明**：
- `video_id`: 视频 UUID
- `camera_name`: 相机名称
- `video_path`: 图像序列目录路径
- `annotations`: 标注列表
  - `frame_number`: 帧号（从0开始）
  - `timestamp`: 时间戳（秒）
  - `text`: 行为推理描述文本
  - `created_at`: 创建时间

### Meta-Action 标注格式

**文件路径**：
- 原始：`{DATA_ROOT}/labels/meta_actions/meta_actions.chunk_*/{uuid}.meta_actions.json`
- 编辑：`{DATA_ROOT}/labels/meta_actions_edit/meta_actions.chunk_*/{uuid}.meta_actions.json`

```json
{
  "video_uuid": "01d3588e-bca7-4a18-8e74-c6cfe9e996db",
  "num_frames": 200,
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
    },
    {
      "frame_index": 13,
      "timestamp_us": 1300000,
      "timestamp_sec": 1.3,
      "long_action": "Gentle accelerate",
      "lat_action": "Go straight",
      "speed": 8.231,
      "acceleration": 0.823,
      "yaw_rate": -0.0098
    },
    {
      "frame_index": 50,
      "timestamp_us": 5000000,
      "timestamp_sec": 5.0,
      "long_action": "Gentle decelerate",
      "lat_action": "Steer left",
      "speed": 11.628,
      "acceleration": -0.503,
      "yaw_rate": 0.0487
    }
  ],
  "action_statistics": {
    "longitudinal": {
      "Maintain speed": 5,
      "Gentle accelerate": 3,
      "Gentle decelerate": 6
    },
    "lateral": {
      "Go straight": 8,
      "Steer left": 3,
      "Steer right": 3
    },
    "total_longitudinal": 14,
    "total_lateral": 14
  },
  "keyframe_indices": {
    "longitudinal": [0, 13, 26, 50, 78, 100, 130, 156, 180],
    "lateral": [0, 50, 78, 100],
    "combined": [0, 13, 26, 50, 78, 100, 130, 156, 180]
  },
  "smooth_data": {
    "timestamp_sec": [0.0, 0.1, 0.2, ...],
    "speed": [6.764, 6.812, 6.851, ...],
    "acceleration": [1.184, 1.102, 1.023, ...],
    "yaw_rate": [-0.0122, -0.0118, -0.0115, ...],
    "long_action": ["Maintain speed", "Maintain speed", "Maintain speed", ...],
    "lat_action": ["Go straight", "Go straight", "Go straight", ...]
  }
}
```

**字段说明**：
- `video_uuid`: 视频 UUID
- `num_frames`: 总帧数
- `num_keyframes`: 关键帧数量
- `keyframes`: 关键帧列表
  - `frame_index`: 帧索引
  - `timestamp_us`: 时间戳（微秒）
  - `timestamp_sec`: 时间戳（秒）
  - `long_action`: 纵向动作标签
  - `lat_action`: 横向动作标签
  - `speed`: 速度（米/秒）
  - `acceleration`: 加速度（米/秒²）
  - `yaw_rate`: 偏航率（弧度/秒）
- `action_statistics`: 动作统计（编辑层为空对象）
- `keyframe_indices`: 关键帧索引（编辑层为空对象）
- `smooth_data`: **每帧完整数据**（用于实时显示，无需计算）
  - `timestamp_sec`: 时间戳列表（秒）
  - `speed`: 速度列表（米/秒）
  - `acceleration`: 加速度列表（米/秒²）
  - `yaw_rate`: 偏航率列表（弧度/秒）
  - `long_action`: 纵向动作标签列表（所有帧）
  - `lat_action`: 横向动作标签列表（所有帧）

**动作分类**：

纵向动作：
- `Maintain speed` - 保持速度
- `Gentle accelerate` - 轻微加速
- `Gentle decelerate` - 轻微减速
- `Strong accelerate` - 强力加速
- `Strong decelerate` - 强力减速
- `Stop` - 停止
- `Reverse` - 倒车

横向动作：
- `Go straight` - 直行
- `Steer left` - 左转
- `Steer right` - 右转
- `Sharp steer left` - 急左转
- `Sharp steer right` - 急右转
- `Reverse left` - 倒车左转
- `Reverse right` - 倒车右转

### 分层存储机制

**读取优先级**：
1. 优先从 `meta_actions_edit/` 读取
2. 如果编辑层不存在，从 `meta_actions/` 读取原始数据

**写入逻辑**：
- 所有用户修改保存到 `meta_actions_edit/`
- 原始 `meta_actions/` 保持不变（只读）

**编辑层特点**：
- 只保留关键帧信息
- `action_statistics` 和 `keyframe_indices` 为空对象 `{}`
- 不包含统计数据，简化存储

### smooth_data 字段说明

**用途**：`smooth_data` 包含所有帧的完整数据，用于实时显示，无需从 egomotion 计算。

**数据来源**：由 `datasets_official_code/3_meta_action_annotation.py` 生成，通过以下流程：
1. 从 egomotion parquet 读取原始数据（vx, vy, ax, curvature 等）
2. 计算平滑后的速度、加速度、偏航率
3. 检测每帧的纵向/横向动作类别
4. 将所有帧数据保存到 `smooth_data`

**优势**：
- **实时性**：无需等待检测，直接从 JSON 读取当前帧动作
- **一致性**：使用与关键帧相同的检测逻辑和阈值
- **简化**：UI 代码不需要维护检测逻辑，只需读取数据

**UI 使用**：
- `VehicleDataPanel`: 显示 speed, acceleration, yaw_rate 折线图
- `AnnotationPanel`: 显示当前帧的 long_action, lat_action
- 轨迹投影: 仍使用原始 egomotion 数据（高精度需求）

## 相机标定数据格式

### camera_intrinsics/*.parquet
**索引**：`(clip_id, camera_name)`

**字段**：
| 字段 | 说明 |
|------|------|
| cx, cy | 主点坐标（像素） |
| width, height | 图像尺寸 |
| bw_poly_0~4 | 黑白响应多项式系数（5个） |

### sensor_extrinsics/*.parquet
**索引**：`(clip_id, sensor_name)`

**字段**：
| 字段 | 说明 |
|------|------|
| qx, qy, qz, qw | 旋转四元数 |
| x, y, z | 平移向量（米） |

## 环境变量配置

### .env 文件
```bash
# 数据集根目录
DATA_ROOT=/path/to/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar

# 标注目录（可选，默认为 DATA_ROOT/labels）
LABELS_DIR=/path/to/labels
```

### 默认路径
- `DATA_ROOT`: 默认 `/home/xingao/data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar`
- `LABELS_DIR`: 默认 `{DATA_ROOT}/labels/`

## 文件命名规则

### 视频 UUID
- 格式：`xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`
- 示例：`01d3588e-bca7-4a18-8e74-c6cfe9e996db`

### Meta-Action 文件名
- 格式：`{uuid}.meta_actions.json`
- 示例：`01d3588e-bca7-4a18-8e74-c6cfe9e996db.meta_actions.json`

### CoC 标注文件名
- 格式：`{uuid}.json`
- 示例：`01d3588e-bca7-4a18-8e74-c6cfe9e996db.json`

## 设计考虑

### Meta-Action vs CoC
- **Meta-Action**: 结构化关键帧标注，自动检测 + 用户确认
- **CoC**: 自由文本行为推理描述，完全手动输入

### 分层存储优势
- **保护原始数据**: 用户修改不影响原始标注
- **版本管理**: 可追踪用户修改
- **灵活恢复**: 可随时恢复到原始状态

### 可扩展性
- 预留字段支持未来功能
- 支持标注元数据（创建时间、修改时间、标注者）
- 支持多种标注类型共存
