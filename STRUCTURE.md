# LabelCoc 项目结构

## 目录结构

```
LabelCoc/
├── main.py                          # 应用入口
├── pyproject.toml                   # 项目配置与依赖
├── .env                             # 环境变量 (DATA_ROOT)
│
├── ui/                              # UI 层
│   ├── main_window.py               # 主窗口 — 数据集加载、提取编排、标注协调
│   └── widgets/
│       ├── multi_camera_player.py   # 6 相机播放器 (2x3 网格)
│       ├── drawing_label.py         # 图像显示 + 轨迹叠加绘制
│       ├── annotation_panel.py      # 标注面板 (CoC / Meta-Action 双模式)
│       ├── extraction_dialog.py     # 视频解码进度对话框
│       ├── video_list.py            # clip 列表 (按 chunk 分组的树形结构)
│       └── vehicle_data_panel.py    # 车辆数据实时折线图
│
├── core/                            # 业务逻辑层
│   ├── dataset_scanner.py           # 从 clip_index.parquet 扫描原始数据集
│   ├── clip_extraction_worker.py    # QThread 后台提取帧 + egomotion
│   ├── image_sequence_manager.py    # 从提取后的图像序列加载帧
│   ├── egomotion_manager.py         # 车辆 egomotion 数据管理
│   ├── coc_manager.py               # CoC 原始数据集标注 CRUD (分层存储)
│   └── meta_action_manager.py       # Meta-Action 关键帧标注 CRUD
│
├── models/                          # 数据模型
│   ├── video.py                     # Video 数据类 (uuid, camera_name, frame_dir, chunk_id)
│   └── annotation.py                # CocKeyframe, CocFile, MetaActionKeyframe, MetaActionFile
│
├── utils/                           # 工具函数
│   ├── data_loaders.py              # egomotion / 相机标定加载
│   ├── trajectory_projection.py     # 轨迹投影计算 (World→Ego→Camera→Pixel)
│   └── camera/
│       ├── base.py                  # 相机抽象基类
│       └── ftheta.py                # FTheta 鱼眼相机模型
│
├── docs/                            # 文档
│   └── DATA_FORMAT.md               # 数据格式说明
│
├── tests/                           # 测试
│   └── archive/                     # 归档的旧测试
│
├── CLAUDE.md                        # AI 助手开发规范
├── STRUCTURE.md                     # 本文件
├── DEVELOPMENT.md                   # 开发日志
├── README.md                        # 项目概述
└── TODO.md                          # 待办事项
```

## 模块职责

### ui/main_window.py
应用核心编排器。负责：
- 启动时读取 `.env` 加载数据集路径
- 通过 `DatasetScanner` 扫描 `clip_index.parquet`，展示 clip 列表
- 用户点击 clip 时检查缓存 → 未缓存则启动 `ClipExtractionWorker` 后台提取
- 提取完成后加载 egomotion、标注、车辆数据
- 切换前视布局时按需提取缺失相机，处理缺失/失败情况

### core/dataset_scanner.py
从原始数据集发现 clip，不依赖预提取的 samples 目录：
- 读取 `clip_index.parquet` 获取 clip UUID 与 chunk 映射
- 检查 `camera/camera_front_wide_120fov/*.zip` 确定可用 chunk
- 返回 `Video` 对象，`frame_dir` 指向缓存路径（可不存在）
- 提供缓存检查 (`is_clip_cached`) 和路径构建 (`get_cache_frame_dir`)

### core/clip_extraction_worker.py
QThread worker，后台执行视频帧 + egomotion 提取：
- 使用 `physical_ai_av.OfflinePhysicalAIAVDatasetInterface` 访问原始数据
- 全局 10Hz 时间线：`np.arange(0, 20.1e6, 1e5)` → 201 帧
- 逐相机解码帧 → JPEG 质量 50 保存到 `/tmp/labelcoc_cache/samples/`
- 插值 egomotion → parquet → 打包到 `/tmp/labelcoc_cache/labels/egomotion_corrected/`
- 跳过已缓存的相机/egomotion
- 支持取消

### core/image_sequence_manager.py
从磁盘加载提取好的图像序列：
- 读取 `frame_XXXXXX.jpg` 文件
- 10Hz 帧率，直接索引访问
- 与提取格式完全兼容

### core/egomotion_manager.py
加载 10Hz 对齐的 egomotion 数据：
- 从 `egomotion_corrected/*.zip` 读取 parquet
- 支持自定义目录（指向缓存或原始数据集）
- 按帧直接索引，无需插值

## 依赖关系

```
main.py
  └─> ui/main_window.py
        ├─> core/dataset_scanner.py        # 扫描原始数据集
        │     └─> models/video.py
        │
        ├─> core/clip_extraction_worker.py # 后台提取
        │     └─> physical_ai_av            # 视频解码 + egomotion 插值
        │
        ├─> ui/widgets/multi_camera_player.py
        │     ├─> core/image_sequence_manager.py
        │     ├─> utils/trajectory_projection.py
        │     │     └─> utils/camera/ftheta.py
        │     └─> utils/data_loaders.py     # egomotion + 标定
        │
        ├─> ui/widgets/video_list.py        # clip 列表
        ├─> ui/widgets/extraction_dialog.py # 解码进度
        ├─> ui/widgets/annotation_panel.py
        │     ├─> core/coc_manager.py
        │     └─> core/meta_action_manager.py
        └─> ui/widgets/vehicle_data_panel.py
              └─> core/egomotion_manager.py
```

## 缓存目录结构

```
/tmp/labelcoc_cache/
├── samples/
│   └── {camera_name}/
│       └── {camera_name}.chunk_XXXX/
│           └── {uuid}/
│               ├── images/
│               │   ├── frame_000000.jpg
│               │   ├── frame_000001.jpg
│               │   └── ... (201 frames, 10Hz, JPEG q50)
│               └── anno/
│                   └── timestamps.parquet
└── labels/
    ├── egomotion_corrected/
    │   └── egomotion.chunk_XXXX.zip   # 内含 {uuid}.egomotion.parquet
    ├── coc/                             # CoC 文本标注 (旧格式)
    │   └── {uuid}.json
    ├── meta_actions/                    # Meta-Action 原始标注 (只读)
    │   └── meta_actions.chunk_XXXX/
    │       └── {uuid}.meta_actions.json
    └── meta_actions_edit/               # Meta-Action 编辑层 (可写)
        └── meta_actions.chunk_XXXX/
            └── {uuid}.meta_actions.json
```
