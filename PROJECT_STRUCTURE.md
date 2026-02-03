# LabelCoc 项目结构

## 目录结构

```
LabelCoc/
├── main.py                          # 应用程序入口点
│
├── ui/                              # 用户界面层
│   ├── __init__.py
│   ├── main_window.py               # 主窗口 (QMainWindow)
│   └── widgets/                     # 自定义UI组件
│       ├── __init__.py
│       ├── video_player.py          # 视频播放器组件
│       ├── annotation_panel.py      # 标注编辑面板
│       ├── video_list.py            # 视频列表/文件浏览器
│       └── timeline_widget.py       # 时间轴控件（可选）
│
├── core/                            # 核心业务逻辑层
│   ├── __init__.py
│   ├── video_manager.py             # 视频加载和管理
│   ├── annotation_manager.py        # 标注CRUD操作
│   └── dataset_scanner.py           # 数据集扫描器
│
├── models/                          # 数据模型层
│   ├── __init__.py
│   ├── annotation.py                # 标注数据模型
│   └── video.py                     # 视频元数据模型
│
├── utils/                           # 工具函数
│   ├── __init__.py
│   ├── file_utils.py                # 文件操作工具
│   ├── video_utils.py               # 视频处理工具
│   └── time_utils.py                # 时间格式化工具
│
├── data/                            # 数据目录（不提交到git）
│   └── PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar/
│       ├── camera/                  # 相机数据（zip文件）
│       ├── calibration/             # 标定数据
│       ├── metadata/                # 元数据
│       └── labels/                  # 原始标注
│
├── labels/                          # 标注输出（不提交到git）
│   └── coc/                         # COC格式标注输出
│
├── tests/                           # 测试代码
│   ├── __init__.py
│   ├── test_video_manager.py
│   ├── test_annotation_manager.py
│   └── test_models.py
│
├── docs/                            # 文档
│   └── (可选的详细文档)
│
├── README.md                        # 项目概述
├── DEVELOPMENT.md                   # 开发规范和进度
├── DATA_FORMAT.md                   # 数据格式说明
├── PROJECT_STRUCTURE.md             # 本文件
├── requirements.txt                 # 依赖列表
└── .gitignore                       # Git忽略规则
```

## 模块职责

### main.py
- 应用程序启动入口
- 初始化PySide6应用
- 创建并显示主窗口
- 异常处理和日志配置

### ui/ - 用户界面层
**职责**: 所有UI相关代码，与核心逻辑分离

#### main_window.py
- 主窗口布局
- 菜单栏、工具栏
- 子窗口协调

#### ui/widgets/
- **video_player.py**: 视频播放、暂停、帧跳转、进度控制
- **annotation_panel.py**: 标注输入、列表显示、编辑删除
- **video_list.py**: 文件浏览器、视频选择
- **timeline_widget.py**: 时间轴可视化（可选高级功能）

### core/ - 核心业务逻辑层
**职责**: 业务逻辑，不包含UI代码

#### video_manager.py
- 扫描数据集目录
- 从zip文件加载视频
- 视频元数据管理
- 临时文件处理

#### annotation_manager.py
- 标注CRUD操作
- 标注文件读写
- 标注验证

#### dataset_scanner.py
- 扫描zip文件
- 解析parquet索引
- 构建视频列表

### models/ - 数据模型层
**职责**: 数据结构定义

#### annotation.py
```python
@dataclass
class Annotation:
    frame_number: int
    timestamp: float
    text: str
    created_at: datetime

@dataclass
class AnnotationFile:
    video_id: str
    camera_name: str
    annotations: List[Annotation]
    created_at: datetime
    updated_at: datetime
    annotator: str
```

#### video.py
```python
@dataclass
class Video:
    uuid: str
    camera_name: str
    zip_path: str
    video_filename: str
    timestamps_file: str
    blurred_boxes_file: str
```

### utils/ - 工具函数
**职责**: 通用工具函数，可复用

#### file_utils.py
- zip文件操作
- 临时文件管理
- 路径处理

#### video_utils.py
- 帧率计算
- 时间戳转换
- 视频信息提取

#### time_utils.py
- 时间格式化
- 时区处理

## 依赖关系

```
main.py
  └─> ui/main_window.py
        ├─> ui/widgets/video_player.py
        │     └─> core/video_manager.py
        │           └─> models/video.py
        │
        ├─> ui/widgets/annotation_panel.py
        │     └─> core/annotation_manager.py
        │           └─> models/annotation.py
        │
        └─> ui/widgets/video_list.py
              └─> core/dataset_scanner.py
                    └─> models/video.py
```

## 设计原则

### 1. 分层架构
- UI层不包含业务逻辑
- Core层不包含UI代码
- 通过信号/槽通信

### 2. 单一职责
- 每个模块只做一件事
- 避免循环依赖

### 3. 可测试性
- 业务逻辑与UI分离
- 便于单元测试

### 4. 可扩展性
- 使用接口抽象
- 便于添加新功能

## 数据流

```
用户操作 (UI)
    ↓
UI Widget (信号)
    ↓
Core Manager (槽函数)
    ↓
Model (数据)
    ↓
文件系统/数据库
    ↓
返回结果 (信号)
    ↓
UI更新
```

## 待扩展

根据未来需求可能添加：
- `config/` - 配置管理
- `services/` - 特定服务（如导出、导入）
- `widgets/advanced/` - 高级UI组件
- `ml/` - 机器学习相关（自动标注等）
