# LabelCoc - 自动驾驶图像序列标注工具

> **AI Assistant Note**: 请参考 [`CLAUDE.md`](CLAUDE.md) 了解项目文件组织规范和开发标准。

## 项目概述

LabelCoc 是一个用于 PhysicalAI 自动驾驶数据集的多相机视频标注工具。它直接读取原始数据集，**按需解码**视频帧和 egomotion 数据到本地缓存，无需预先提取全部图像，大幅节省磁盘空间。

### 核心功能
- **按需解码** - 点击 clip 后自动从原始视频提取帧到 `/tmp`，缓存复用
- **6 相机同步播放** - 2x3 网格同时显示多相机视角（10Hz）
- **前视切换** - Wide Front / Tele Front 一键切换
- **精确帧控制** - 播放/暂停/逐帧前进后退
- **实时数据可视化** - 速度、加速度、偏航率折线图
- **Meta-Action 标注** - 纵向/横向动作关键帧标注
- **轨迹投影** - 自车未来运动轨迹投影到前视相机

### 技术栈
- **UI**: PySide6 (Qt6)
- **视频解码**: physical_ai_av (SeekVideoReader)
- **图像处理**: OpenCV
- **数据可视化**: pyqtgraph
- **包管理**: uv

## 快速开始

### 环境配置

在项目根目录创建 `.env` 文件：

```
DATA_ROOT=/path/to/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar
```

### 安装与运行

```bash
uv sync
uv run python main.py
```

启动后会自动从 `.env` 读取数据集路径。如未配置，可通过 `File > Open Dataset` (Ctrl+O) 手动选择。

## 数据流

```
PhysicalAI 原始数据集
├── camera/{camera_name}/{camera_name}.chunk_XXXX.zip   # H.265 视频
├── clip_index.parquet                                   # clip 索引
└── labels/egomotion/egomotion.chunk_XXXX.zip            # 原始 egomotion
        │
        │  用户点击 clip（按需提取）
        ▼
/tmp/labelcoc_cache/
├── samples/{camera}/{camera}.chunk_XXXX/{uuid}/images/frame_XXXXXX.jpg
└── labels/egomotion_corrected/egomotion.chunk_XXXX.zip
        │
        │  应用加载
        ▼
ImageSequenceManager / EgomotionManager / CocManager / MetaActionManager
```

## 使用指南

1. **选择 clip** - 右下角树形列表按 chunk 分组，点击 UUID
2. **首次加载** - 弹出解码进度条，提取完成后自动加载
3. **前视切换** - 下拉框切换 Wide Front / Tele Front
4. **播放控制** - ▶ Play / ◀ Previous / ▶ Next / 进度条拖拽
5. **轨迹显示** - 勾选 "Trajectory: Show"
6. **Meta-Action 标注** - 添加关键帧，编辑纵向/横向动作
7. **保存** - Ctrl+S

## 快捷键

- `Ctrl+O` - 打开数据集
- `Ctrl+S` - 保存标注
- `Ctrl+Q` - 退出

## 文档

- [STRUCTURE.md](STRUCTURE.md) - 项目目录结构
- [CLAUDE.md](CLAUDE.md) - AI 助手开发规范
- [DEVELOPMENT.md](DEVELOPMENT.md) - 开发日志
