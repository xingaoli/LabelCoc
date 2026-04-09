# 项目开发日志

## 2026-04-09 CoC 标注功能（原始数据集层）

### 变更动机
原始数据集 `labels/coc/coc.chunk_XXXX/{uuid}.coc.json` 中已有 CoC 标注数据（`keyframe_coc_results` 列表），但应用未读取显示。需要支持读取原始标注、显示、以及用户添加新标注。

### 完成内容

- **CocKeyframe / CocFile 数据模型** — 新增于 `models/annotation.py`
  - 解析原始 `keyframe_coc_results` 格式，忽略 `inference_timestamps` 字段
  - `keyframe_index` 自动递增
- **CocManager** — 新建 `core/coc_manager.py`
  - 分层存储：`coc/`（只读原始层）+ `coc_edit/`（可写编辑层）
  - 加载优先读 edit 层，保存只写 edit 层，原始数据不被修改
- **AnnotationPanel CoC 面板改造** — 替换旧的无状态文本标注 UI
  - 显示当前帧 CoC 标注状态和 cot 文本
  - 输入框 + Add/Delete 按钮
  - CoC keyframe 列表（双击跳转帧）
- **MainWindow 集成 CocManager** — 信号/槽连接
  - 加载 clip 时自动读取原始 CoC 数据
  - 添加/删除操作即时保存
- **清理旧代码** — 删除 `Annotation`、`AnnotationFile`、`AnnotationManager`（旧格式已废弃）

### 文件变更

| 文件 | 操作 |
|------|------|
| `models/annotation.py` | 修改 — 删除 Annotation/AnnotationFile，新增 CocKeyframe/CocFile |
| `core/coc_manager.py` | 新建 — CocManager 分层 CRUD |
| `core/annotation_manager.py` | 删除 |
| `ui/widgets/annotation_panel.py` | 修改 — CoC 面板改造为 keyframe 模式 |
| `ui/main_window.py` | 修改 — 集成 CocManager，移除旧 annotation 引用 |
| `core/__init__.py` | 修改 |
| `models/__init__.py` | 修改 |

## 2026-04-09 Meta-Action 关键帧添加修复

### 变更动机
当视频没有对应的 meta-action 注释文件时，用户点击 "Add Keyframe" 会返回而不做任何操作（而不是创建新文件）。

### 完成内容

- **MetaActionManager.create_new()** — 新增方法，为视频创建空的 meta-action 文件
  - 自动设置正确的 `current_chunk` 格式（`meta_actions.chunk_XXXX`）
  - 初始化空的 keyframes、action_statistics、keyframe_indices、smooth_data
  - 默认 num_frames=201（10Hz × 20.1秒）
- **MainWindow._on_meta_action_add_keyframe** — 修改为在未加载时先创建新文件
- **类型注解修复** — `MetaActionManager.__init__` 参数改为 `Optional[str]`

### 文件变更

| 文件 | 操作 |
|------|------|
| `core/meta_action_manager.py` | 新增 `create_new()` 方法，修复类型注解 |
| `ui/main_window.py` | 修改 `_on_meta_action_add_keyframe` |

---

## 2026-04-09 按需视频解码 + 前视切换重构

### 变更动机
之前需要预先提取所有相机图像到 `{DATA_ROOT}/samples/`，占用大量磁盘空间。现在直接从原始数据集读取，按需解码到 `/tmp` 缓存。

### 完成内容

#### 新增：按需解码系统

- **DatasetScanner 重写** — 从扫描 `samples/` 目录改为读取 `clip_index.parquet` + 检查 `camera/*.zip`，按 chunk 分组展示 clip
- **ClipExtractionWorker** — QThread 后台 worker，使用 `physical_ai_av.OfflinePhysicalAIAVDatasetInterface` 解码视频帧和插值 egomotion
- **ExtractionDialog** — 解码进度对话框（QLabel + QProgressBar）
- **缓存机制** — 提取结果存入 `/tmp/labelcoc_cache/`，跨会话复用，跳过已缓存的相机

#### 重构：前视相机切换

- **CAMERA_LAYOUTS 简化** — 从 4 种布局改为 2 种（Wide Front / Tele Front），均为 6 相机显示
- **默认 6 相机** — 启动即显示全部 6 个相机，前视默认 Wide
- **按需提取缺失相机** — 切换到 Tele 时，若未缓存则后台提取
- **缺失相机容错** — 若数据集无 Tele zip，弹窗警告并自动回退到 Wide

#### 其他修改

- **Video 模型** — 新增 `chunk_id: int` 字段
- **EgomotionManager** — 支持 `egomotion_dir_override` 参数指向缓存
- **data_loaders.py** — `load_egomotion()` 支持自定义目录
- **MultiCameraPlayer** — 新增 `egomotion_dir_override` 属性用于轨迹投影
- **main.py** — 移除 `external_code` 的 sys.path 引用

### 文件变更

| 文件 | 操作 |
|------|------|
| `core/dataset_scanner.py` | 重写 |
| `core/clip_extraction_worker.py` | 新增 |
| `ui/widgets/extraction_dialog.py` | 新增 |
| `ui/widgets/multi_camera_player.py` | 修改 |
| `ui/widgets/video_list.py` | 修改 |
| `ui/main_window.py` | 大幅修改 |
| `core/egomotion_manager.py` | 修改 |
| `utils/data_loaders.py` | 修改 |
| `models/video.py` | 修改 |
| `main.py` | 修改 |

---

## 2026-02-11 Meta-Action 数据格式优化

### 变更
- 使用 `smooth_data` 替代实时计算，UI 直接从 JSON 读取动作类别
- `curvature` → `yaw_rate`（偏航率）作为横向度量
- `MetaActionKeyframe`、`MetaActionFile` 模型更新

---

## 2026-02-10 Meta-Action 标注功能

### 变更
- Meta-Action 关键帧标注（纵向 + 横向动作分类）
- 分层存储（meta_actions/ 只读 + meta_actions_edit/ 可写）
- 双模式标注面板（CoC / Meta-Action）

---

## 2026-02-10 图像序列替代视频解码

### 变更
- 从 H.265 视频解码改为加载预提取图像序列 (frame_XXXXXX.jpg)
- 新增 ImageSequenceManager
- EgomotionManager 简化为直接帧索引访问

---

## 2026-02-03 轨迹投影功能

### 变更
- 自车未来 5 秒运动轨迹投影到前视相机
- 坐标系转换：World → Ego → Camera → Pixel
- FTheta 鱼眼相机模型支持
- DrawingLabel 组件支持轨迹叠加绘制

---

## 2026-02-02 项目初始化

### 初始实现
- PySide6 多相机播放器 (6 相机 2x3 网格)
- 图像序列加载、egomotion 数据可视化
- CoC 文本标注
- 项目结构搭建
