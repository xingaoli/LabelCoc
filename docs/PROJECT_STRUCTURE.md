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
│       ├── annotation_panel.py      # 标注编辑面板（CoC + Meta-Action）
│       ├── video_list.py            # 视频列表/文件浏览器
│       └── vehicle_data_panel.py    # 车辆数据折线图
│
├── core/                            # 核心业务逻辑层
│   ├── __init__.py
│   ├── image_sequence_manager.py    # 图像序列加载管理
│   ├── annotation_manager.py        # CoC标注CRUD操作
│   ├── meta_action_manager.py       # Meta-Action标注CRUD操作
│   ├── dataset_scanner.py           # 数据集扫描器
│   └── egomotion_manager.py         # 车辆数据管理
│
├── models/                          # 数据模型层
│   ├── __init__.py
│   ├── annotation.py                # 标注数据模型（CoC + Meta-Action）
│   └── video.py                     # 视频元数据模型
│
├── utils/                           # 工具函数
│   ├── __init__.py
│   ├── trajectory_projection.py     # 轨迹投影计算
│   ├── meta_action_detector.py      # Meta-Action检测逻辑
│   ├── camera/                      # 相机模型
│   │   ├── __init__.py
│   │   ├── base.py                  # 相机基类
│   │   └── ftheta.py                # FTheta鱼眼相机模型
│   └── data_loaders.py              # 数据加载工具
│
├── {DATA_ROOT}/                     # 数据集目录（不提交到git）
│   └── PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar/
│       ├── camera/                  # 相机数据（zip文件）
│       ├── calibration/             # 相机标定数据
│       │   ├── camera_intrinsics/   # 内参
│       │   └── sensor_extrinsics/   # 外参
│       ├── labels/                  # 原始标注
│       │   ├── egomotion_corrected/ # 校正后的egomotion数据
│       │   ├── coc/                 # CoC格式标注
│       │   └── meta_actions/        # Meta-Action标注
│       └── frames/                  # 预提取的图像序列
│
├── {DATA_ROOT}/labels/              # 标注输出（数据集目录，不提交）
│   ├── coc/                         # CoC格式标注输出
│   ├── meta_actions/                # Meta-Action原始标注（只读）
│   └── meta_actions_edit/           # Meta-Action编辑层（用户修改）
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
├── DEVELOPMENT.md                   # 开发日志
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
- Meta-Action模式集成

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
- 双模式标注面板（CoC / Meta-Action）
- CoC模式：文本输入、列表显示、编辑删除
- Meta-Action模式：
  - 实时显示纵向/横向动作检测
  - 关键帧添加/删除
  - 所有关键帧列表
  - 双击跳转
- 模式切换下拉框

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
- CoC标注CRUD操作
- 标注文件读写（JSON格式）
- 标注验证
- 使用环境变量配置路径（LABELS_DIR）

#### meta_action_manager.py
- Meta-Action标注CRUD操作
- 分层读取：优先从meta_actions_edit/读取，否则从meta_actions/读取
- 关键帧添加/删除
- 保存到编辑层（不修改原始文件）
- 按chunk组织文件

#### dataset_scanner.py
- 扫描帧目录
- 解析UUID和相机名
- 构建视频列表

#### egomotion_manager.py
- 加载校正后的egomotion数据（egomotion_corrected）
- 按帧直接索引访问（已与相机帧对齐，无需插值）
- 返回车辆状态数据（速度、加速度、曲率等）

### models/ - 数据模型层
**职责**: 数据结构定义

#### annotation.py
```python
# CoC 标注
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

# Meta-Action 标注
@dataclass
class MetaActionKeyframe:
    frame_index: int
    timestamp_us: int
    timestamp_sec: float
    long_action: str      # 纵向动作
    lat_action: str       # 横向动作
    speed: float
    acceleration: float
    curvature: float

@dataclass
class MetaActionFile:
    video_uuid: str
    num_frames: int
    num_keyframes: int
    keyframes: List[MetaActionKeyframe]
    action_statistics: dict
    keyframe_indices: dict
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

#### meta_action_detector.py
- 实时Meta-Action检测
- 纵向动作分类（加速度、速度判断）
- 横向动作分类（曲率判断）
- 单帧检测函数

#### camera/
**base.py**
- 相机抽象基类

**ftheta.py**
- FTheta鱼眼相机模型实现
- 世界坐标到像素坐标转换

#### data_loaders.py
- 加载egomotion数据
- 加载相机标定数据
- 环境变量支持（DATA_ROOT, LABELS_DIR）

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
        │           └─> utils/camera/
        │
        ├─> ui/widgets/annotation_panel.py
        │     ├─> core/annotation_manager.py
        │     │     └─> models/annotation.py
        │     │
        │     └─> core/meta_action_manager.py
        │           ├─> models/annotation.py
        │           └─> utils/meta_action_detector.py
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

### Meta-Action标注流程
```
用户操作 (UI)
    ↓
切换到 Meta-Action 模式
    ↓
帧变化 → EgomotionManager.get_data_at_frame()
    ↓
MetaActionDetector.detect_meta_actions()
    ↓
显示检测到的动作 (long_action, lat_action)
    ↓
用户点击 "Add as Keyframe"
    ↓
MetaActionManager.add_keyframe()
    ↓
保存到 meta_actions_edit/{chunk}/{uuid}.json
```

### 分层读取逻辑
```
MetaActionManager.load(video_uuid)
    ↓
检查 meta_actions_edit/ 是否存在
    ├─ 存在 → 加载编辑层数据
    └─ 不存在 → 加载 meta_actions/ 原始数据
    ↓
返回 MetaActionFile
```

## 关键设计决策

1. **图像序列而非视频解码**：避免H265解码问题，提供更稳定的图像加载
2. **校正后的egomotion数据**：已与相机帧对齐，无需时间戳插值
3. **环境变量配置**：灵活的数据集路径配置（DATA_ROOT, LABELS_DIR）
4. **Meta-Action分层存储**：原始层（只读）+ 编辑层（用户修改），保护原始数据
5. **实时动作检测**：每帧实时计算纵向/横向动作，用户只需确认关键帧
6. **轨迹投影**：基于FTheta相机模型的未来轨迹可视化
7. **Chunk文件组织**：按chunk分组组织文件，便于大规模数据管理
