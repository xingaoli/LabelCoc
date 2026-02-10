# LabelCoc - 自动驾驶图像序列标注工具

> **🤖 AI Assistant Note**: 请参考 [`CLAUDE.md`](CLAUDE.md) 了解项目文件组织规范和开发标准（测试、示例、文档的存放位置）。

## 项目概述

一个用于自动驾驶数据集的多相机图像序列标注工具，支持6相机同步播放、实时车辆数据显示、关键帧行为推理文本标注、轨迹投影可视化。

### 核心功能
- **6相机同步播放** - 同时显示多个相机视角
- **精确帧控制** - 播放/暂停/逐帧前进后退
- **实时数据可视化** - 速度、加速度、转向、油门折线图
- **文本标注** - 按关键帧添加行为推理标注
- **轨迹投影** - 自车未来运动轨迹投影到前视相机
- **智能搜索** - 树形列表 + UUID搜索

### 技术栈
- **UI框架**: PySide6 (Qt6官方Python绑定)
- **图像加载**: OpenCV (图像序列)
- **数据可视化**: pyqtgraph (实时折线图)
- **数据存储**: JSON格式
- **开发环境**: Ubuntu 24.04, Python 3.12, uv包管理

## 快速开始

### 环境配置

设置数据集路径（二选一）：

```bash
# 方式1: 设置环境变量
export DATA_ROOT=/path/to/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar

# 方式2: 在项目根目录创建 .env 文件
echo "DATA_ROOT=/path/to/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar" > .env
```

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

测试代码位于 `tests/` 目录。

### 运行测试

```bash
# 运行特定测试
uv run python tests/1_test_image_sequence.py

# 或使用 pytest（如果配置）
uv run pytest tests/
```

### 配置数据集路径

部分测试需要真实数据集，设置环境变量：

```bash
export DATA_ROOT=/path/to/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar
```

## 项目结构

```
LabelCoc/
├── main.py                          # 应用入口
├── CLAUDE.md                        # 项目规范文档
├── DEVELOPMENT.md                   # 开发日志
├── README.md                        # 项目概述（本文件）
├── TODO.md                          # 待办事项
├── ui/                              # UI组件
│   ├── main_window.py               # 主窗口
│   └── widgets/                     # 自定义控件
│       ├── video_list.py            # 视频列表（树形+搜索）
│       ├── multi_camera_player.py   # 多相机播放器
│       ├── vehicle_data_panel.py    # 车辆数据折线图
│       ├── drawing_label.py         # 轨迹叠加绘制
│       └── annotation_panel.py      # 标注面板
├── core/                            # 核心逻辑
│   ├── image_sequence_manager.py    # 图像序列加载管理
│   ├── annotation_manager.py        # 标注CRUD
│   ├── dataset_scanner.py           # 数据集扫描
│   └── egomotion_manager.py         # 车辆数据管理
├── models/                          # 数据模型
│   ├── annotation.py                # 标注数据模型
│   └── video.py                     # 视频元数据模型
├── utils/                           # 工具函数
│   ├── trajectory_projection.py     # 轨迹投影计算
│   └── data_loaders.py              # 数据加载工具
├── docs/                            # 文档
│   ├── PROJECT_STRUCTURE.md         # 项目结构说明
│   ├── DATA_FORMAT.md               # 数据格式说明
│   ├── features/                    # 功能特性文档
│   └── archive/                     # 归档文档
├── examples/                        # 示例代码
│   └── demo_trajectory_projection.py
├── tests/                           # 测试代码
│   └── archive/                     # 归档测试
├── data/                            # 数据目录（不提交）
│   └── PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar/
└── labels/                          # 标注输出（不提交）
    └── coc/                         # JSON格式标注
```

## 功能特性

### 1. 多相机播放器
- **6相机同步显示** - 2x3网格布局
- **5种布局模式** - Wide Front / Tele Front / Wide+L/R / All 6 Cams
- **播放控制** - ▶ Play / ⏸ Pause / ◀ Previous / ▶ Next
- **进度控制** - 拖动滑块快速跳转
- **帧信息** - 显示当前帧号和时间戳

### 2. 轨迹投影
- **自车轨迹可视化** - 未来5秒运动轨迹
- **坐标转换** - World → Ego → Camera → Pixel
- **渐变显示** - 绿色（当前）→ 红色（5秒后）
- **前视相机支持** - front_wide / front_tele
- **开关控制** - 复选框切换显示

### 3. 车辆数据实时显示
- **速度** (km/h) - 绿色折线
- **加速度** (m/s²) - 橙色折线
- **转向/曲率** - 蓝色折线
- **油门** (%) - 红色折线
- **最近200帧** - 滚动显示

### 4. 视频列表
- **树形结构** - 按相机分组
- **UUID搜索** - 实时过滤

### 5. 标注功能
- **文本标注** - 行为推理描述
- **按帧标注** - 精确到关键帧
- **JSON存储** - labels/coc/[UUID].json

## 使用指南

### 基本操作
1. **选择视频** - 右侧树形列表点击视频
2. **播放控制** - 使用播放按钮
3. **轨迹显示** - 勾选 "Trajectory: Show" 显示轨迹
4. **添加标注** - 暂停后输入文本并添加
5. **查看数据** - 右侧折线图实时更新

### 快捷键（计划中）
- `Space` - 播放/暂停
- `←/→` - 上一帧/下一帧
- `Ctrl+S` - 保存标注
- `Ctrl+O` - 打开数据集
- `Ctrl+Q` - 退出

## 文档

- [DEVELOPMENT.md](DEVELOPMENT.md) - 开发日志
- [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) - 项目结构
- [docs/DATA_FORMAT.md](docs/DATA_FORMAT.md) - 数据格式
- [docs/features/](docs/features/) - 功能特性文档

## 许可证

待定
