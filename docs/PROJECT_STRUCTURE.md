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
│       ├── multi_camera_player.py   # 多相机播放器组件
│       ├── drawing_label.py         # 轨迹叠加绘制组件
│       ├── annotation_panel.py      # 标注编辑面板
│       ├── video_list.py            # 视频列表/文件浏览器
│       └── vehicle_data_panel.py    # 车辆数据折线图
│
├── core/                            # 核心业务逻辑层
│   ├── __init__.py
│   ├── image_sequence_manager.py    # 图像序列加载管理
│   ├── annotation_manager.py        # 标注CRUD操作
│   ├── dataset_scanner.py           # 数据集扫描器
│   └── egomotion_manager.py         # 车辆数据管理
│
├── models/                          # 数据模型层
│   ├── __init__.py
│   ├── annotation.py                # 标注数据模型
│   └── video.py                     # 视频元数据模型
│
├── utils/                           # 工具函数
│   ├── __init__.py
│   ├── trajectory_projection.py     # 轨迹投影计算
│   └── data_loaders.py              # 数据加载工具
│
├── data/                            # 数据目录（不提交到git）
│   └── PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar/
│       ├── camera/                  # 相机数据（zip文件）
│       ├── labels/                  # 标注数据
│       │   ├── egomotion_corrected/ # 校正后的egomotion数据
│       │   └── coc/                 # 原始标注
│       └── frames/                  # 预提取的图像序列
│
├── labels/                          # 标注输出（不提交到git）
│   └── coc/                         # COC格式标注输出
│
├── tests/                           # 测试代码
│   └── archive/                     # 归档的旧测试
│
├── docs/                            # 文档
│   ├── PROJECT_STRUCTURE.md         # 项目结构（本文档）
│   ├── DATA_FORMAT.md               # 数据格式说明
│   ├── features/                    # 功能特性文档
│   │   └── trajectory_projection.md
│   └── archive/                     # 归档文档
│
├── examples/                        # 示例代码
│   └── demo_trajectory_projection.py
│
├── README.md                        # 项目概述
├── DEVELOPMENT.md                   # 开发规范和进度
├── CLAUDE.md                        # 项目规范文档
├── TODO.md                          # 待办事项
├── pyproject.toml                   # 项目配置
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
- 主窗口布局（视频播放器75% + 右侧控制面板）
- 菜单栏、工具栏
- 子窗口协调
- 信号连接

#### ui/widgets/

**multi_camera_player.py**
- 6相机图像序列同步播放
- 5种布局模式（Wide Front / Tele Front / Wide+L/R / All 6 Cams）
- 播放/暂停控制、帧跳转、进度控制
- 轨迹投影显示
- 跳帧播放（5/10帧）

**drawing_label.py**
- 图像显示组件（替代QLabel）
- 轨迹叠加绘制（渐变线、起点/终点标记、方向箭头）
- 坐标转换（原始图像 → 屏幕坐标）

**annotation_panel.py**
- 标注输入、列表显示
- 编辑删除
- 双击跳转

**video_list.py**
- 文件浏览器、视频选择
- 树形结构按相机分组
- UUID实时搜索过滤

**vehicle_data_panel.py**
- 车辆数据折线图（速度、加速度、转向、油门）
- 最近200帧滚动显示
- 帧变化时动态显示

### core/ - 核心业务逻辑层
**职责**: 业务逻辑，不包含UI代码

#### image_sequence_manager.py
- 从预提取的帧目录加载图像序列
- 10Hz固定帧率
- 直接索引访问帧
- 帧号与时间戳转换

#### annotation_manager.py
- 标注CRUD操作
- 标注文件读写（JSON格式）
- 标注验证

#### dataset_scanner.py
- 扫描帧目录
- 解析UUID和相机名
- 构建视频列表

#### egomotion_manager.py
- 加载校正后的egomotion数据（egomotion_corrected）
- 按帧直接索引访问（已与相机帧对齐，无需插值）
- 返回车辆状态数据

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
    frame_dir: str          # 图像序列目录路径
    chunk_name: str         # Chunk目录名

    @property
    def annotation_filename(self) -> str:
        return f"{self.uuid}.json"
```

### utils/ - 工具函数
**职责**: 通用工具函数，可复用

#### trajectory_projection.py
- 轨迹投影计算（World → Ego → Camera → Pixel）
- 时间插值获取未来轨迹位姿
- FTheta鱼眼相机模型投影

#### data_loaders.py
- 加载egomotion数据
- 加载相机标定数据
- 环境变量支持（DATA_ROOT）

## 依赖关系

```
main.py
  └─> ui/main_window.py
        ├─> ui/widgets/multi_camera_player.py
        │     └─> core/image_sequence_manager.py
        │           └─> models/video.py
        │
        ├─> ui/widgets/drawing_label.py
        │     └─> utils/trajectory_projection.py
        │
        ├─> ui/widgets/annotation_panel.py
        │     └─> core/annotation_manager.py
        │           └─> models/annotation.py
        │
        ├─> ui/widgets/vehicle_data_panel.py
        │     └─> core/egomotion_manager.py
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
文件系统
    ↓
返回结果 (信号)
    ↓
UI更新
```

## 关键设计决策

1. **图像序列而非视频解码**：避免H265解码问题，提供更稳定的图像加载
2. **校正后的egomotion数据**：已与相机帧对齐，无需时间戳插值
3. **环境变量配置**：灵活的数据集路径配置
4. **JSON标注格式**：通用、工具支持好
5. **轨迹投影**：基于FTheta相机模型的未来轨迹可视化
