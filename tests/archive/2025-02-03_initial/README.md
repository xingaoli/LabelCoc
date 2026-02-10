# 归档说明：初始测试版本

## 归档日期
2025-02-03

## 归档原因
重构测试结构，采用渐进式测试方案（01-05顺序）以更好地帮助理解项目。

## 文件列表

| 文件 | 说明 | 独特价值 |
|------|------|----------|
| `test_basic.py` | 基础导入和模型测试 | 已被01、02覆盖 |
| `test_gui.py` | GUI窗口测试 | 已被04、05覆盖 |
| `test_launch.py` | 应用启动测试 | 已被05覆盖 |
| `test_run.py` | 简单运行测试 | 已被05覆盖 |
| `test_tree_widget.py` | 树形控件测试 | 包含详细的树形控件测试逻辑 |
| `test_search_detailed.py` | 搜索功能测试 | 包含UUID搜索的详细测试 |
| `test_multi_camera.py` | 多相机测试 | 包含多相机同步播放测试 |
| `test_trajectory_projection.py` | 轨迹投影测试（初版） | 包含轨迹投影的初步实现 |
| `test_trajectory_projection_fixed.py` | 轨迹投影测试（修复版） | 包含轨迹投影的修复版本 |
| `test_data_loading.py` | 数据加载测试 | 已被03覆盖 |

## 参考价值

### `test_drawing_label.py`
- 独立的DrawingLabel测试窗口
- 包含轨迹绘制的交互式测试
- 可用于调试绘图功能

### `test_multi_camera.py`
- 多相机同步播放的详细测试
- 可用于验证相机间同步

### `test_data_loading.py`
- 数据加载的端到端测试
- 包含实际数据的加载验证

## 如何使用

如果需要参考这些测试：

```bash
# 运行归档的测试
cd tests/archive/2025-02-03_initial
uv run python test_drawing_label.py
```

注意：归档的测试可能依赖旧的项目结构，运行前可能需要调整。
