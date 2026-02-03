# 错误报告记录

## 如何报告错误

当您遇到错误时，请提供以下信息：

### 1. 错误发生的时间
- 日期：__________
- 时间：__________

### 2. 错误发生的场景
- [ ] 启动应用时
- [ ] 加载数据集时
- [ ] 选择视频时
- [ ] 播放视频时
- [ ] 添加标注时
- [ ] 保存标注时
- [ ] 其他：__________

### 3. 完整的错误信息
请复制粘贴终端显示的错误堆栈信息，包括：
```
（在此处粘贴错误信息）
```

### 4. 重现步骤
1.
2.
3.

---

## 当前已知的错误

### ❌ 错误 #1: 选中视频时崩溃

**日期**: 2026-02-02

**场景**: 在视频列表中点击选中视频时

**错误信息**:
```
Traceback (most recent call last):
  File "/home/xingao/code/LabelCoc/ui/main_window.py", line 243, in _on_video_selected
    self.multi_camera_player.load_videos(video.uuid)
  File "/home/xingao/code/LabelCoc/ui/widgets/multi_camera_player.py", line 229, in load_videos
    container = self.layout().itemAt(1).layout().itemAtPosition(i // 2, i % 2).widget()
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'widget'
```

**问题原因**:
- 在 `load_videos()` 方法中，清空所有6个显示位置时
- 某些位置在3相机或1相机模式下是空的，返回 `None`
- 代码试图调用 `None.widget()` 导致崩溃

**代码位置**: `ui/widgets/multi_camera_player.py` 第229-239行

**临时解决方案**:
需要添加 None 检查：
```python
container = self.layout().itemAt(1).layout().itemAtPosition(i // 2, i % 2).widget()
if container:  # 添加这个检查
    container_layout = container.layout()
    ...
```

**状态**: ⏳ 待修复

---

## 测试结果（2026-02-02）

### 测试环境
- 系统：Linux 6.8.0-40-generic
- Python版本：通过uv运行
- 测试时间：2026-02-02

### 测试项目
- ✅ Python语法检查（所有文件）
- ✅ 应用启动测试
- ✅ MultiCameraPlayer初始化
- ✅ _on_jump_changed方法
- ✅ Layout combo (4个选项)
- ✅ Jump combo (2个选项)

### 测试结论
**应用可以正常启动，未发现初始化错误。**

如果您遇到了运行时错误，可能是以下原因：
1. 数据集路径问题
2. 视频文件读取问题
3. UI操作时的特定场景

请提供具体的错误信息，以便我明天进行修复。
