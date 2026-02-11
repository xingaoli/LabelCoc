# 项目开发日志

## 2026-02-11 Meta-Action 数据格式优化

### 今日完成

#### ✅ 使用 smooth_data 替代实时计算

**问题**：
- 之前需要从 egomotion 实时计算每帧的动作类别
- UI 代码耦合了检测逻辑（`meta_action_detector.py`）
- curvature 作为横转向度量不够准确

**解决方案**：
- 修改生成脚本 `3_meta_action_annotation.py`，在 `smooth_data` 中包含每帧的动作类别
- 使用 `yaw_rate`（偏航率）替代 `curvature`（曲率）作为横向度量
- UI 直接从 JSON 读取数据，无需计算

**技术改动**：

1. **数据模型更新** (`models/annotation.py`)
   - `MetaActionKeyframe.curvature` → `yaw_rate` (弧度/秒）
   - `MetaActionFile` 添加 `smooth_data` 字段
   - 添加 `get_raw_data_at_frame()` 方法获取每帧数据

2. **MetaActionManager 更新** (`core/meta_action_manager.py`)
   - `add_keyframe()` 参数：curvature → yaw_rate
   - 添加 `get_raw_data_at_frame()` 方法

3. **UI 组件更新**
   - `AnnotationPanel`: "Curvature" → "Yaw Rate (rad/s)"
   - `VehicleDataPanel`: "Steer" → "Yaw Rate"，范围 `(-0.01, 0.01)` → `(-0.5, 0.5)`
   - 支持两种数据源：smooth_data (dict) 和 egomotion (DataFrame)

4. **MainWindow 更新** (`ui/main_window.py`)
   - 保留 `egomotion_manager`（轨迹投影需要原始数据）
   - `_update_meta_action_ui_for_current_frame()` 使用 `smooth_data` 直接读取动作
   - 移除实时检测逻辑

5. **生成脚本更新** (`datasets_official_code/3_meta_action_annotation.py`)
   - `smooth_data` 添加 `long_action` 和 `lat_action` 列表

**数据流变化**：

```
之前: Egomotion → 实时计算 → 显示
现在: smooth_data → 直接读取 → 显示
```

**收益**：
- **性能提升**: 无需实时计算，直接从 JSON 读取
- **代码简化**: UI 不再依赖检测器
- **数据一致**: 使用与关键帧相同的动作标注

**向后兼容**：
- `MetaActionKeyframe.from_dict()` 支持旧的 `curvature` 字段
- `VehicleDataPanel.load_data()` 自动检测数据类型

---

## 2026-02-10 Meta-Action 标注功能实现

### 今日完成

#### ✅ Meta-Action 标注功能完整实现

**核心功能**：
- Meta-Action 关键帧标注（纵向 + 横向动作分类）
- 实时动作检测（从 egomotion 数据自动计算）
- 分层存储设计（原始层 + 编辑层）
- 与 CoC 标注模式切换支持

**动作分类**（基于 CoC 论文 Table 5）：
- **纵向动作**：Gentle accelerate, Gentle decelerate, Maintain speed, Stop, Strong accelerate, Strong decelerate, Reverse
- **横向动作**：Go straight, Steer left, Steer right, Sharp steer left, Sharp steer right, Reverse left, Reverse right

**技术实现**：

1. **新增 MetaActionManager** (`core/meta_action_manager.py`)
   - 分层读取：优先从 `meta_actions_edit/` 加载，否则从 `meta_actions/` 加载
   - 关键帧 CRUD：添加、删除、查询
   - 按chunk组织文件：`meta_actions_edit/{chunk_name}/{uuid}.egomotion.meta_actions.json`
   - 保护原始数据：编辑层不修改原始文件

2. **新增 MetaActionDetector** (`utils/meta_action_detector.py`)
   - 实时检测纵向动作（基于加速度、速度）
   - 实时检测横向动作（基于曲率）
   - 提取自官方代码 `datasets_official_code/physical_ai_av_datasets_src/3_meta_action_annotation.py`
   - 单帧检测函数，无需平滑处理

3. **更新 AnnotationPanel** (`ui/widgets/annotation_panel.py`)
   - 双模式支持：CoC 文本标注 / Meta-Action 关键帧标注
   - 模式切换下拉框
   - Meta-Action 模式：
     - 实时显示当前帧检测到的动作
     - 显示是否为关键帧
     - 添加/删除关键帧按钮
     - 所有关键帧列表
   - 默认使用 Meta-Action 模式

4. **更新数据模型** (`models/annotation.py`)
   - 新增 `MetaActionKeyframe` 数据类
   - 新增 `MetaActionFile` 数据类
   - 支持关键帧 CRUD 操作

5. **环境变量配置**
   - 添加 `LABELS_DIR` 环境变量支持（默认：`{DATA_ROOT}/labels/`）
   - 标注路径从项目根目录迁移到数据集目录

**数据流**：
```
用户操作 → 帧变化 → EgomotionManager.get_data_at_frame()
    ↓
MetaActionDetector.detect_meta_actions(vx, vy, ax, curvature)
    ↓
显示 long_action, lat_action, speed, acceleration, curvature
    ↓
用户点击 "Add as Keyframe"
    ↓
MetaActionManager.add_keyframe()
    ↓
保存到 meta_actions_edit/{chunk}/{uuid}.json
```

**文件组织**：
```
{DATA_ROOT}/labels/
├── coc/                      # CoC 标注（文本）
├── meta_actions/             # Meta-Action 原始标注（只读）
│   └── meta_actions.chunk_0000/
│       └── {uuid}.egomotion.meta_actions.json
└── meta_actions_edit/        # Meta-Action 编辑层（用户修改）
    └── meta_actions.chunk_0000/
        └── {uuid}.egomotion.meta_actions.json
```

#### ✅ 代码清理

**删除未使用的文件**：
- `core/video_manager.py` - 被 ImageSequenceManager 取代
- `utils/file_utils.py` - 未使用
- `utils/video_utils.py` - 未使用

**删除未使用的函数** (`utils/data_loaders.py`)：
- `find_video_file()`
- `load_video_frame_info()`
- `get_frame_timestamp()`
- `load_sample_data()`

**更新 `utils/__init__.py`**：
- 移除已删除模块的导入
- 保留 trajectory_projection 和 camera 相关导入

#### ✅ Bug 修复

**修复 Video 模型缺少 zip_path 属性问题**：
- `AnnotationManager.create_new()` 尝试访问 `video.zip_path`
- 修改为使用 `video.frame_dir` 代替

#### ✅ 文档更新

- 更新 README.md：添加 Meta-Action 功能说明
- 更新 PROJECT_STRUCTURE.md：添加新模块和流程图
- 更新 DATA_FORMAT.md：添加 Meta-Action 格式说明

### 当前状态

✅ Meta-Action 标注功能完整实现
✅ 实时动作检测正常工作
✅ 分层存储机制正确实现
✅ UI 默认使用 Meta-Action 模式
✅ 代码清理完成
✅ 文档更新完成

### 已知问题

无重大问题

### 后续计划

- [ ] 添加批量标注功能
- [ ] 性能优化：缓存动作检测结果
- [ ] 支持自定义动作分类阈值

---

## 2026-02-10 图像序列替代视频解码

### 今日完成

#### ✅ 核心架构重构

**问题**：H265视频解码存在问题，部分相机出现绿色/紫色竖条

**解决方案**：从视频解码改为加载预提取的图像序列

**技术变更**：

1. **新增 ImageSequenceManager** (`core/image_sequence_manager.py`)
   - 从预提取的帧目录加载图像 (frame_XXXXXX.jpg)
   - 10Hz固定帧率
   - 直接索引访问，无需时间戳插值
   - 更稳定的图像加载

2. **Video模型更新** (`models/video.py`)
   - 删除：`zip_path`, `video_filename`, `timestamps_filename`, `blurred_boxes_filename`
   - 新增：`frame_dir` (图像序列目录路径), `chunk_name`
   - 更新工厂方法：`from_frame_directory()`

3. **EgomotionManager简化** (`core/egomotion_manager.py`)
   - 使用 `egomotion_corrected` 数据（已与相机帧对齐）
   - 删除时间戳插值逻辑
   - 直接帧索引访问：`get_data_at_frame(frame_number)`
   - 删除 `get_data_at_timestamp()` 方法

4. **环境变量配置**
   - 支持通过 `DATA_ROOT` 环境变量配置数据集路径
   - `.env` 文件支持

#### ✅ 项目重组

**文档整理**：
- 删除 `CHANGELOG.md`（712行，内容迁移到 DEVELOPMENT.md）
- 删除 `docs/development/` 目录，文档移到根目录
- 新增 `docs/PROJECT_STRUCTURE.md` 和 `docs/DATA_FORMAT.md`
- 新增 `CLAUDE.md` 项目规范文档
- 清空 `TODO.md`

**测试归档**：
- 将所有旧测试移至 `tests/archive/`
  - `tests/archive/2025-02-03_initial/` - 初版测试
  - `tests/archive/2026-02-10/` - 图像序列迁移前测试

**代码清理**：
- 删除 `utils/interpolation.py`（不再需要时间插值）
- 删除 `utils/camera/` 目录（未使用）

### 当前状态

✅ 图像序列加载正常工作
✅ Egomotion数据与相机帧完全对齐
✅ 项目结构清晰规范
✅ 文档完整更新

### 已知问题

无重大问题

### 后续计划

- [ ] 添加新的单元测试
- [ ] 性能优化：图像缓存策略
- [ ] 支持更多相机类型

---

## 2026-02-03 项目规范文档化

## 2026-02-03 项目规范文档化

**文档更新**：
- README.md 添加 AI 助手提示，指向 `.claude/PROJECT_GUIDELINES.md`
- 修复文档路径引用（DEVELOPMENT.md → docs/development/DEVELOPMENT.md）
- 确保未来 AI 会话能发现项目组织标准

**目的**：
- 跨 AI 会话保持项目文件组织一致性
- 自动发现测试、示例、文档的存放规范
- 避免根目录临时文件混乱

---

## 2026-02-03 项目整理与轨迹投影功能完成

### 今日完成

#### ✅ 轨迹投影功能完整实现

**核心功能**：
- 自车未来运动轨迹投影到前视摄像头
- 坐标系转换：World → Ego-t0 → Camera → Pixel
- 时间插值：Cubic Spline (位置) + SLERP (旋转)
- FTheta鱼眼相机模型支持
- 真实数据测试通过（94%投影有效点）

**UI集成**：
- MultiCameraPlayer集成轨迹显示
- DrawingLabel组件支持轨迹叠加绘制
- 复选框控制轨迹开关
- 实时更新轨迹投影
- 支持front_wide和front_tele前视相机

**可视化效果**：
- 轨迹线：渐变色（绿色当前 → 红色5秒后）
- 起点：绿色圆圈标记
- 终点：红色星形标记
- 方向箭头：黄色箭头指示轨迹方向

**技术实现**：
```
新增文件：
├── utils/
│   ├── camera/
│   │   ├── base.py              # 相机基类
│   │   └── ftheta.py            # FTheta相机模型
│   ├── interpolation.py         # 时间插值
│   ├── trajectory_projection.py # 轨迹投影
│   └── data_loaders.py          # 数据加载
├── ui/widgets/
│   └── drawing_label.py         # 轨迹叠加组件
└── examples/
    └── demo_trajectory_projection.py  # Demo脚本
```

#### ✅ 项目目录结构重组

**问题**：根目录文件混乱，test文件散落，md文件过多且重复

**解决方案**：
1. **创建标准目录结构**
   - `docs/` - 分类存放文档
   - `examples/` - 示例代码
   - `tests/` - 测试文件

2. **移动测试文件**
   - 所有 `test_*.py` 移至 `tests/` 目录
   - 保持测试功能完整性

3. **整理文档**
   - `docs/development/` - 开发相关文档
     - DEVELOPMENT.md
     - PROJECT_STRUCTURE.md
   - `docs/data/` - 数据格式文档
     - DATA_FORMAT.md
   - `docs/features/` - 功能特性文档
     - trajectory_projection.md（合并3个轨迹投影文档）

4. **删除冗余文件**
   - `dataset.py`（空文件）
   - `ERROR_REPORT.md`（问题已解决）
   - `PROJECT_STATUS.md`（临时文件）
   - `UI_INTEGRATION_PLAN.md`（已完成）
   - `TRAJECTORY_PROJECTION_README.md`（已合并）
   - `TRAJECTORY_PROJECTION_SUMMARY.md`（已合并）

5. **移动Demo脚本**
   - `demo_trajectory_projection.py` → `examples/`

**最终根目录文件**：
```
LabelCoc/
├── main.py                 # 应用入口
├── README.md               # 项目概述
├── CHANGELOG.md           # 更新日志
└── TODO.md                # 待办事项
```

#### ✅ 依赖管理优化

**CPU版PyTorch配置**：
```toml
[tool.uv.sources]
torch = { index = "torch-cpu" }

[[tool.uv.index]]
name = "torch-cpu"
url = "https://download.pytorch.org/whl/cpu"
explicit = true
```

**好处**：
- 只安装CPU版本（无需GPU）
- 包体积更小（~200MB vs ~2GB）
- 安装速度更快
- 功能完全满足需求

**新增依赖**：
- torch>=2.0.0 (CPU版)
- scipy>=1.10.0 (插值、旋转)
- matplotlib>=3.7.0 (可视化)

### 技术变更

#### 关键文件修改

**ui/widgets/multi_camera_player.py**:
- 替换QLabel为DrawingLabel支持轨迹叠加
- 添加轨迹数据加载（egomotion + 相机标定）
- 添加轨迹投影计算
- 添加"Trajectory: Show"复选框控制
- 修改`_update_display()`集成轨迹绘制

**ui/widgets/drawing_label.py**:
- 实现轨迹叠加绘制功能
- 支持渐变色轨迹线
- 支持起点、终点、方向箭头标记
- 自动坐标转换（原始图像坐标 → 屏幕坐标）

**utils/trajectory_projection.py**:
- 实现完整的坐标系转换链
- 支持pandas DataFrame和numpy数组输入
- 时间插值获取轨迹位姿
- FTheta相机投影

**utils/data_loaders.py**:
- 支持PhysicalAI数据集格式
- 从zip/parquet加载数据
- 相机标定数据加载
- 自动缓存视频文件

**pyproject.toml**:
- 添加torch、scipy、matplotlib依赖
- 配置CPU版PyTorch索引

### 测试结果

**轨迹投影测试**（clip_id: 0a0684be-9eb3-4431-a4e7-df826224c6be）:
```
时间戳范围: -0.19s ~ 79.64s
Egomotion记录: 2402条
相机: 前视wide 120fov, 分辨率: 1920x1080

未来轨迹: 5秒，0.1秒间隔（50个点）
有效投影: 47/50点（94%）
像素范围:
  X: [944.4, 953.9]  图像中心偏右
  Y: [525.9, 979.9]  从上方到下方
```

### 当前状态

✅ 轨迹投影功能完整实现并测试通过
✅ UI集成完成，轨迹可实时显示
✅ 项目目录结构清晰、规范
✅ 依赖管理优化，使用CPU版PyTorch
✅ 文档整理完成，分类清晰

### 已知问题

无重大问题

### 后续计划

#### 短期（优先级中）
- [ ] 性能优化：缓存轨迹计算结果
- [ ] 添加轨迹参数配置（时长、间隔等）
- [ ] 支持更多相机类型

#### 长期（优先级低）
- [ ] 轨迹预测算法（恒速模型、卡尔曼滤波等）
- [ ] 历史轨迹显示
- [ ] 批量处理GPU加速

---

## 2026-02-02 按需加载与布局优化

### 今日完成

#### ✅ 修复布局切换错误
- **问题**: 选择视频时出现 `AttributeError: 'NoneType' object has no attribute 'widget'`
- **原因**: `load_videos()` 方法中未检查布局项是否为None
- **解决**: 添加完整的None检查，适配不同数量的摄像头布局

#### ✅ 摄像头按需加载优化
**核心改进**：根据选择的布局模式，只加载需要的摄像头视频流

**原实现**：
- 选择视频时加载所有7个摄像头的视频
- 即使只需要显示1个摄像头，也会加载全部
- 浪费内存和加载时间

**新实现**：
- `MainWindow._on_video_selected()`: 根据当前布局只加载需要的摄像头
- `MainWindow._on_layout_changed()`: 切换布局时重新加载对应摄像头
- 性能提升显著：
  - 1摄像头模式：只加载1个（原7个）
  - 3摄像头模式：只加载3个（原7个）
  - 6摄像头模式：只加载6个（原7个）

**技术实现**：
- 添加 `layout_changed` 信号，通知主窗口重新加载
- 使用 `_load_videos_for_current_layout()` 辅助方法
- 加载前先关闭所有VideoManager释放资源

#### ✅ 摄像头布局重新设计
**新增5种布局模式**：
1. **Wide Front (1 cam)** - 仅前视广角，显示在第一行中间
2. **Tele Front (1 cam)** - 仅前视长焦，显示在第一行中间
3. **Wide Front + L/R (3 cams)** - 左前 + 前视广角 + 右前
4. **All 6 Cams (Wide Front)** - 所有6个摄像头（前视广角）
5. ~~All 6 Cams (Tele Front)~~ - 已删除，统一使用Wide

**布局优化**：
- 网格从 3×2 改为 2×3（2行3列）
- 第一行：左前 + 前视 + 右前
- 第二行：左后 + 后视 + 右后
- 单摄像头自动居中显示在第一行中间
- 容器尺寸调整为适应3列布局（210×180）

#### ✅ 车辆数据折线图修复
**问题1：切换视频不重置**
- 折线图数据继续累积，显示错误
- **解决**：添加 `clear_data()` 方法，切换视频时清空

**问题2：拖动进度条逻辑错误**
- 往回拖动时折线图继续向后画，不会缩短
- **解决**：重新设计数据存储和显示逻辑

**新实现**：
- `load_data(dataframe, fps)`: 切换视频时加载并预处理所有帧数据
- `set_frame(frame_number)`: 根据当前帧显示从0到当前的数据
- 数据预处理为numpy数组，提升性能
- 支持200帧滚动显示窗口

**技术改进**：
- 添加 `EgomotionManager.get_all_data()` 方法
- 使用pandas DataFrame批量处理
- 帧变化时只更新显示，不重复计算

#### ✅ UI布局重新设计
**原布局**：
```
┌────────┬──────────────────┬────────┐
│ Videos │ Multi-Camera     │ Labels │
│ (20%)  │ + Vehicle (60%)  │ (20%)  │
└────────┴──────────────────┴────────┘
```

**新布局**：
```
┌──────────────────────────┬──────────────┐
│                          │ Annotations  │
│                          ├──────────────┤
│  Multi-Camera View       │ Vehicle Data │
│  (75%, 从最左边开始)       ├──────────────┤
│                          │ Videos       │
│                          │ (在右下方)   │
└──────────────────────────┴──────────────┘
```

**改进点**：
- 视频播放器占据75%宽度，显示更大更清晰
- 视频列表移到右下方，不占用主要空间
- 右侧使用垂直分割器：标注 | 车辆数据 | 视频列表
- 所有分割线可拖动调整

### 技术变更

#### 文件修改

**ui/widgets/multi_camera_player.py**:
- 更新 `CAMERA_LAYOUTS` 定义（5种模式，删除Tele模式）
- 添加 `layout_changed` 信号
- 修改 `_on_layout_changed()` 发送信号
- 修改 `_init_ui()` 创建2×3网格
- 修改 `load_videos()` 添加None检查，支持单摄像头居中
- 更新容器尺寸（210×180）

**ui/main_window.py**:
- 添加 `current_video_uuid` 和 `all_videos_by_camera` 成员变量
- 添加 `_load_videos_for_current_layout()` 方法
- 修改 `_on_video_selected()` 实现按需加载
- 添加 `_on_layout_changed()` 槽处理布局切换
- 修改 `_on_frame_changed()` 调用 `set_frame()`
- 重新设计 `_init_ui()` 布局结构

**ui/widgets/vehicle_data_panel.py**:
- 完全重写数据存储逻辑
- 添加 `load_data(dataframe, fps)` 方法
- 修改 `set_frame(frame_number)` 实现正确显示
- 更新 `clear_data()` 清空所有数据
- 移除循环缓冲区逻辑

**core/egomotion_manager.py**:
- 添加 `get_all_data()` 方法返回完整DataFrame

### 设计理由

**按需加载**：
- 用户反馈：选择单个摄像头模式时加载速度应该更快
- 技术实现：根据布局动态加载需要的摄像头
- 性能提升：内存占用减少，启动速度加快

**布局优化**：
- 用户反馈：2×3布局更符合视觉逻辑（前一行，后一行）
- 单摄像头居中：更符合用户习惯
- 容器尺寸调整：适应3列布局，减少黑边

**折线图修复**：
- 用户反馈：切换视频和拖动进度条时折线图显示错误
- 技术方案：预处理所有数据，根据帧号动态显示
- 性能优化：numpy数组操作，避免重复计算

**UI布局重新设计**：
- 用户反馈：视频列表占用左侧大条空间不合理
- 改进方案：移到右下方，视频播放器从最左边开始
- 效果：视频显示区域更大，观看体验更好

### 当前状态
✅ 应用正常启动和运行
✅ 5种相机布局正常工作
✅ 按需加载摄像头视频
✅ 折线图切换视频自动重置
✅ 折线图拖动进度条正确显示
✅ 新UI布局工作正常

### 已知问题
无重大问题

---

## 2026-02-02 UI简化与控制优化

### 今日完成

#### ✅ 修复初始化错误
- 修复 `load_videos()` 方法中 `positions` 未定义的问题
- 修复 `jump_combo` 初始化顺序问题
- 应用现在可以正常启动和运行

#### ✅ 简化UI控制
**移除的功能：**
- 质量选择器（Turbo/Low/Medium/High）
- 速度倍率控制（0.5x/1x/2x/10x）
- `playback_speed` 和 `display_scale` 变量
- 所有性能相关的复杂控制选项

**保留和优化的功能：**
- 相机布局选择器：4种模式
  - Front Wide (1 cam) - 仅前视广角
  - Front Wide + L/R (3 cams) - 前视广角 + 左右侧相机
  - Front Wide (6 cams) - 前视广角 + 全部6个相机
  - Front Tele (6 cams) - 前视长焦 + 全部6个相机
- 跳帧控制：5 frames / 10 frames（播放时跳过指定帧数）
- 手动控制：◀ Previous / ▶ Next（逐帧，每次1帧）
- 进度条：快速跳转到任意帧

#### ✅ 播放逻辑优化
- 跳帧选择器改变时自动更新 `skip_frames` 值
- 默认跳帧数：5 frames
- 播放时按选定跳帧数前进（5帧或10帧）
- 手动控制不受影响，保持逐帧精确控制
- 计时器间隔根据 FPS 和跳帧数自动调整

### 技术变更

#### 文件修改
- **ui/widgets/multi_camera_player.py**
  - 简化 `CAMERA_LAYOUTS` 定义（4种模式）
  - 移除 `_on_speed_changed()` 和 `_on_quality_changed()` 方法
  - 新增 `_on_jump_changed()` 方法
  - 简化 `__init__()` 初始化
  - 修复 `load_videos()` 中的 `positions` 定义

### 设计理由

用户反馈：
- 之前的速度/质量控制"太多、不明显"
- 希望简化控制选项，更直观易用

解决方案：
- 保留核心功能：布局切换、手动帧控制
- 简化为单一跳帧控制：播放时跳过N帧
- 用户可随时暂停，使用手动控制精确查看每一帧

### 当前状态
✅ 应用可正常启动
✅ 4种相机布局正常工作
✅ 跳帧播放功能正常
✅ 手动逐帧控制保持不变

### ⚠️ 已知问题

#### 选中视频时崩溃（待修复）
**错误**: `AttributeError: 'NoneType' object has no attribute 'widget'`
**位置**: `ui/widgets/multi_camera_player.py:229`
**原因**: 在 `load_videos()` 清空显示时，未检查布局项是否为 None
**复现**: 在视频列表中点击选择视频
**修复**: 添加 None 检查

---

## 2026-02-02 项目初始化与核心功能开发

### 今日完成功能

#### ✅ 项目基础设施
- [x] 项目结构设计
- [x] 技术栈选型（PySide6 + OpenCV）
- [x] 依赖管理配置（uv + pyproject.toml）
- [x] 文档体系建立
- [x] Git忽略规则配置

#### ✅ 数据层（models/）
- [x] Annotation - 标注数据模型
- [x] AnnotationFile - 标注文件模型
- [x] Video - 视频元数据模型

#### ✅ 业务逻辑层（core/）
- [x] DatasetScanner - 数据集扫描器
  - 扫描zip文件中的视频
  - 按相机分组
  - 过滤隐藏目录（.cache等）
- [x] VideoManager - 视频管理器
  - 从zip文件提取视频到临时文件
  - OpenCV帧级精确控制
  - 临时文件自动清理
- [x] AnnotationManager - 标注管理器
  - JSON格式标注CRUD
  - 自动保存/加载
- [x] EgomotionManager - 车辆数据管理器
  - 读取egomotion parquet数据
  - 按帧查找车辆状态
  - 时间戳对齐

#### ✅ UI组件层（ui/widgets/）
- [x] VideoList - 视频列表组件
  - 树形结构按相机分组
  - UUID实时搜索过滤
  - 双击展开/折叠
- [x] MultiCameraPlayer - 多相机播放器
  - 6相机同步显示（3x2网格）
  - 可切换相机布局（wide/tele）
  - 播放/暂停控制
  - 逐帧前进/后退
  - 进度条跳转
  - 帧信息显示
- [x] VehicleDataPanel - 车辆数据面板
  - 实时折线图显示
  - 速度、加速度、转向、油门
  - 最近200帧滚动显示
  - 坐标轴和刻度
- [x] AnnotationPanel - 标注面板
  - 文本输入
  - 标注列表
  - 双击跳转

#### ✅ 主窗口（ui/main_window.py）
- [x] 三栏布局（视频列表 | 播放器+数据 | 标注）
- [x] 菜单栏（文件、帮助）
- [x] 状态栏
- [x] 信号连接完整
- [x] 数据集自动加载

---

## 技术实现细节

### 数据流程

```
1. 数据集加载
   DatasetScanner -> 扫描zip文件 -> Video对象列表

2. 视频选择
   用户点击视频 -> 找到所有相机同UUID视频 -> VideoManager加载

3. 视频播放
   VideoManager -> OpenCV解码 -> 多相机显示

4. 车辆数据
   EgomotionManager -> 读取parquet -> 按帧查询 -> 折线图更新

5. 标注操作
   用户输入 -> AnnotationManager -> JSON保存
```

### 关键技术决策

1. **PySide6而非PyQt6**：LGPL许可证，Qt官方支持
2. **JSON而非YAML**：更通用，工具支持好
3. **OpenCV精确控制**：帧级访问，便于后续图像处理
4. **pyqtgraph绘图**：高性能实时数据可视化
5. **临时文件策略**：从zip提取后自动清理
6. **循环缓冲区**：折线图200帧滚动显示

---

## 当前功能清单

### 核心功能
- ✅ 多相机视频同步播放
- ✅ 自动播放/暂停
- ✅ 逐帧精确控制
- ✅ 实时车辆数据显示
- ✅ 视频搜索（树形+搜索框）
- ✅ 文本标注（按帧）
- ✅ 标注保存（JSON格式）

### UI特性
- ✅ 6相机3x2网格布局
- ✅ 可调整面板大小（Splitter）
- ✅ 实时折线图（4个指标）
- ✅ 播放控制按钮
- ✅ 进度条
- ✅ 帧信息显示
- ✅ 状态提示

---

## 已知问题

### 视频解码问题
- **问题**：部分相机视频（如camera_rear_right_70fov）出现绿色/紫色竖条
- **原因**：OpenCV对H265支持有限
- **影响**：视觉干扰，但不影响标注功能
- **待解决**：评估是否需要切换到PyAV或其他解码器

### 性能考虑
- **视频加载**：6个视频同时加载到内存
- **优化方向**：可考虑懒加载或缓存策略

---

## 待办事项

### 短期（优先级高）
1. 键盘快捷键支持
   - 空格：播放/暂停
   - 左右箭头：逐帧
   - 上下箭头：快进/快退
2. 标注数据验证
3. 错误处理增强

### 中期（优先级中）
1. 标注导出功能（CSV、Excel）
2. 标注搜索和过滤
3. 批量标注功能
4. 视频预处理（缓存优化）

### 长期（优先级低）
1. 多相机同步校准
2. 标注数据统计分析
3. 自动标注建议（基于ML）
4. 用户配置管理

---

## 技术债务

### 代码质量
- [ ] 添加单元测试
- [ ] 添加类型注解
- [ ] 完善文档字符串
- [ ] 错误日志系统

### 架构优化
- [ ] 考虑使用信号总线解耦组件
- [ ] 抽象视频加载接口（支持多种来源）
- [ ] 配置管理（默认路径、布局等）

---

## 数据统计

### 当前数据集
- **总视频数**：6993个
- **相机数量**：7个
- **相机列表**：
  - camera_cross_left_120fov (999 videos)
  - camera_cross_right_120fov (999 videos)
  - camera_front_tele_30fov (999 videos)
  - camera_front_wide_120fov (999 videos)
  - camera_rear_left_70fov (999 videos)
  - camera_rear_right_70fov (999 videos)
  - camera_rear_tele_30fov (999 videos)

### Egomotion数据
- **字段数**：15个
- **主要字段**：
  - timestamp, qx, qy, qz, qw（旋转）
  - x, y, z（位置）
  - vx, vy, vz（速度）
  - ax, ay, az（加速度）
  - curvature（曲率）

---

## 文件清单

### 核心代码
```
LabelCoc/
├── main.py                        # 应用入口
├── ui/
│   ├── main_window.py             # 主窗口（已更新）
│   └── widgets/
│       ├── video_list.py          # 树形视频列表
│       ├── multi_camera_player.py # 多相机播放器
│       ├── vehicle_data_panel.py  # 车辆数据折线图
│       └── annotation_panel.py    # 标注面板
├── core/
│   ├── dataset_scanner.py         # 数据集扫描
│   ├── video_manager.py           # 视频管理
│   ├── annotation_manager.py      # 标注管理
│   └── egomotion_manager.py       # 车辆数据管理
└── models/
    ├── annotation.py              # 标注模型
    └── video.py                   # 视频模型
```

### 文档
```
├── README.md                      # 项目概述
├── DEVELOPMENT.md                 # 开发规范
├── DATA_FORMAT.md                 # 数据格式说明
├── PROJECT_STRUCTURE.md           # 架构文档
└── CHANGELOG.md                   # 本文件 - 更新日志
```

---

## 使用指南

### 启动应用
```bash
# 安装依赖
uv sync

# 运行应用
uv run python main.py
```

### 基本操作
1. **选择视频**：左侧树形列表点击
2. **播放控制**：
   - ▶ Play：自动播放
   - ⏸ Pause：暂停
   - ◀/▶：逐帧调整
3. **添加标注**：
   - 暂停视频
   - 右侧输入文本
   - 点击 Add Annotation
4. **查看数据**：底部折线图实时显示

### 标注数据位置
```
labels/coc/[UUID].json
```

---

## 下次开发建议

### 优先级排序
1. **键盘快捷键** - 提升操作效率
2. **标注导出** - 便于数据分析
3. **性能优化** - 视频缓存策略
4. **H265解码** - 解决绿色竖条问题

### 技术准备
- 熟悉PySide6的键盘事件处理
- 了解pandas数据导出
- 评估视频解码方案（PyAV/ffmpeg）

---

## 总结

今天完成了LabelCoc项目的核心功能，包括：
- ✅ 完整的MVP（最小可行产品）
- ✅ 多相机视频播放
- ✅ 实时车辆数据可视化
- ✅ 标注功能
- ✅ 完整的项目文档

项目已具备基本可用性，可以开始进行实际的标注工作。后续可以根据实际使用反馈进行优化和扩展。
