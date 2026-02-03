# 项目开发日志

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
