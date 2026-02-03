# 数据格式文档

## 数据集结构

### 目录组织
```
data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar/
├── camera/                          # 相机数据
│   ├── camera_front_wide_120fov/    # 前视广角
│   ├── camera_front_tele_30fov/     # 前视长焦
│   ├── camera_rear_left_70fov/      # 后视左侧
│   ├── camera_rear_right_70fov/     # 后视右侧
│   ├── camera_cross_left_120fov/    # 交叉左侧
│   ├── camera_cross_right_120fov/   # 交叉右侧
│   ├── camera_rear_tele_30fov/      # 后视长焦
│   └── [camera_name].chunk_*.zip    # 数据包
├── calibration/                     # 标定数据
├── metadata/                        # 元数据
├── labels/                          # 原始标注
│   └── coc/                         # COC格式标注
├── clip_index.parquet              # 片段索引
└── features.csv                    # 特征文件
```

## 视频数据格式

### Zip文件内容
每个zip文件包含多个视频样本，每个样本包括：

```
[UUID].[camera_name].mp4                    # H265视频
[UUID].[camera_name].timestamps.parquet     # 时间戳
[UUID].[camera_name].blurred_boxes.parquet  # 模糊框
```

### 示例
```
25cd4769-5dcf-4b53-a351-bf2c5deb6124.camera_front_wide_120fov.mp4
25cd4769-5dcf-4b53-a351-bf2c5deb6124.camera_front_wide_120fov.timestamps.parquet
25cd4769-5dcf-4b53-a351-bf2c5deb6124.camera_front_wide_120fov.blurred_boxes.parquet
```

## 标注数据格式（待设计）

### 方案A: YAML格式
```yaml
# labels/coc/[UUID].yaml
video_id: "25cd4769-5dcf-4b53-a351-bf2c5deb6124"
camera_name: "camera_front_wide_120fov"
video_path: "data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar/camera/camera_front_wide_120fov/camera_front_wide_120fov.chunk_0000.zip"
created_at: "2026-02-02T15:30:00Z"
updated_at: "2026-02-02T16:00:00Z"
annotator: "username"

annotations:
  - frame_number: 1234
    timestamp: 12.34  # 秒
    text: "车辆变道"
    created_at: "2026-02-02T15:35:00Z"

  - frame_number: 5678
    timestamp: 56.78
    text: "行人穿越"
    created_at: "2026-02-02T15:40:00Z"
```

### 方案B: JSON格式
```json
{
  "video_id": "25cd4769-5dcf-4b53-a351-bf2c5deb6124",
  "camera_name": "camera_front_wide_120fov",
  "video_path": "data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar/camera/camera_front_wide_120fov/camera_front_wide_120fov.chunk_0000.zip",
  "created_at": "2026-02-02T15:30:00Z",
  "updated_at": "2026-02-02T16:00:00Z",
  "annotator": "username",
  "annotations": [
    {
      "frame_number": 1234,
      "timestamp": 12.34,
      "text": "车辆变道",
      "created_at": "2026-02-02T15:35:00Z"
    },
    {
      "frame_number": 5678,
      "timestamp": 56.78,
      "text": "行人穿越",
      "created_at": "2026-02-02T15:40:00Z"
    }
  ]
}
```

## 时间戳数据格式

### timestamps.parquet
包含每帧的时间戳信息（待确认具体字段）

## 模糊框数据格式

### blurred_boxes.parquet
包含隐私模糊区域信息（待确认具体字段）

## 索引数据格式

### clip_index.parquet
所有视频片段的索引信息（待确认具体字段）

## 标注输出目录

```
labels/coc/
├── [UUID1].yaml  # 或 .json
├── [UUID2].yaml
└── ...
```

### 命名规则
使用视频UUID作为文件名，确保一一对应

## 设计考虑

### 待确定问题
1. 是否需要支持多相机同步标注？
2. 是否需要存储标注的置信度？
3. 是否需要支持标注标签/分类？
4. 是否需要版本控制？

### 扩展性考虑
- 预留字段支持未来功能
- 支持标注元数据（创建时间、修改时间、标注者）
- 支持标注间的关系（前后关联）
