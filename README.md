# LabelCoc - 自动驾驶视频标注工具

> **🤖 AI Assistant Note**: 请参考 [`.claude/PROJECT_GUIDELINES.md`](.claude/PROJECT_GUIDELINES.md) 了解项目文件组织规范和开发标准（测试、示例、文档的存放位置）。

## 项目概述

一个用于自动驾驶数据集的多相机视频标注工具，支持6相机同步播放、实时车辆数据显示、关键帧行为推理文本标注。

### 核心功能
- **6相机同步播放** - 同时显示多个相机视角
- **精确帧控制** - 播放/暂停/逐帧前进后退
- **实时数据可视化** - 速度、加速度、转向、油门折线图
- **文本标注** - 按关键帧添加行为推理标注
- **智能搜索** - 树形列表 + UUID搜索

### 技术栈
- **UI框架**: PySide6 (Qt6官方Python绑定)
- **视频处理**: OpenCV (H265解码)
- **数据可视化**: pyqtgraph (实时折线图)
- **数据存储**: JSON格式
- **开发环境**: Ubuntu 24.04, Python 3.12, uv包管理

## 快速开始

### 安装依赖
```bash
# 使用uv（推荐）
uv sync

# 或使用pip
pip install -r requirements.txt
```

### 运行应用
```bash
uv run python main.py
```

## 测试

项目包含5个渐进式测试，帮助你逐步理解项目机制：

### 测试概览

| 测试文件 | 内容 | 依赖 | 数据集需求 |
|---------|------|------|-----------|
| `01_test_models.py` | 数据模型（Annotation, Video） | 无 | 无 |
| `02_test_core_managers.py` | 核心管理器（标注、数据集扫描、视频管理） | 01 | 可选 |
| `03_test_utils.py` | 工具函数（相机模型、轨迹投影） | 01-02 | **必需** |
| `04_test_widgets.py` | UI组件测试 | 01-03 | 无 |
| `05_test_integration.py` | 集成测试（端到端） | 01-04 | **必需** |

### 运行测试

```bash
# 依次运行所有测试（推荐顺序）
uv run python tests/01_test_models.py
uv run python tests/02_test_core_managers.py
uv run python tests/03_test_utils.py
uv run python tests/04_test_widgets.py
uv run python tests/05_test_integration.py
```

### 配置数据集路径

测试03和05需要真实数据集。在项目根目录创建 `.env` 文件：

```bash
# 方式1: 使用DATA_ROOT
DATA_ROOT=/path/to/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar

# 方式2: 使用LABELCOC_DATASET_PATH
LABELCOC_DATASET_PATH=/path/to/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar
```

### 测试说明

1. **测试01-02**: 无需数据集，可立即运行
2. **测试03**: 需要数据集，测试相机模型和轨迹投影
3. **测试04**: 需要GUI环境（DISPLAY或WAYLAND_DISPLAY）
4. **测试05**: 完整的端到端测试，验证所有组件协同工作

## 项目结构

```
LabelCoc/
├── main.py                  # 应用入口
├── ui/                      # UI组件
│   ├── main_window.py       # 主窗口
│   └── widgets/             # 自定义控件
│       ├── video_list.py    # 视频列表（树形+搜索）
│       ├── multi_camera_player.py  # 6相机播放器
│       ├── vehicle_data_panel.py   # 车辆数据折线图
│       └── annotation_panel.py     # 标注面板
├── core/                    # 核心逻辑
│   ├── video_manager.py     # 视频加载管理
│   ├── annotation_manager.py  # 标注CRUD
│   ├── dataset_scanner.py   # 数据集扫描
│   └── egomotion_manager.py # 车辆数据管理
├── models/                  # 数据模型
│   ├── annotation.py        # 标注数据模型
│   └── video.py             # 视频元数据模型
├── data/                    # 数据目录
│   └── PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar/
└── labels/                  # 标注输出
    └── coc/                 # JSON格式标注
```

## 功能特性

### 1. 多相机播放器
- **6相机同步显示** - 3x2网格布局
- **播放控制** - ▶ Play / ⏸ Pause / ◀ Previous / ▶ Next
- **布局切换** - 前视广角/长焦选择
- **进度控制** - 拖动滑块快速跳转
- **帧信息** - 显示当前帧号和时间戳

### 2. 车辆数据实时显示
- **速度** (km/h) - 绿色折线
- **加速度** (m/s²) - 橙色折线
- **转向/曲率** - 蓝色折线
- **油门** (%) - 红色折线
- **最近200帧** - 滚动显示

### 3. 视频列表
- **树形结构** - 按相机分组
- **UUID搜索** - 实时过滤
- **7个相机** - 共6993个视频

### 4. 标注功能
- **文本标注** - 行为推理描述
- **按帧标注** - 精确到关键帧
- **JSON存储** - labels/coc/[UUID].json
- **自动保存** - Ctrl+S快捷键

## 使用指南

### 基本操作
1. **选择视频** - 左侧树形列表点击视频
2. **播放控制** - 使用播放按钮或快捷键
3. **添加标注** - 暂停后输入文本并添加
4. **查看数据** - 底部折线图实时更新

### 快捷键（计划中）
- `Space` - 播放/暂停
- `←/→` - 上一帧/下一帧
- `Ctrl+S` - 保存标注
- `Ctrl+O` - 打开数据集
- `Ctrl+Q` - 退出

## 开发规范

见 [docs/development/DEVELOPMENT.md](docs/development/DEVELOPMENT.md)

## 数据格式

见 [docs/data/DATA_FORMAT.md](docs/data/DATA_FORMAT.md)

## 更新日志

见 [CHANGELOG.md](CHANGELOG.md)

## 许可证

待定
