# 待办事项清单

## 🔴 紧急修复（优先级最高）

### 1. 修复选中视频时崩溃
- [ ] 文件：`ui/widgets/multi_camera_player.py`
- [ ] 位置：第 229-239 行，`load_videos()` 方法
- [ ] 问题：清空6个显示位置时未检查 None
- [ ] 修复方案：
  ```python
  # 修改前：
  container = self.layout().itemAt(1).layout().itemAtPosition(i // 2, i % 2).widget()
  if container:
      container_layout = container.layout()

  # 修改后：
  container = self.layout().itemAt(1).layout().itemAtPosition(i // 2, i % 2)
  if container and container.widget():
      widget = container.widget()
      container_layout = widget.layout()
      # ...
  ```

---

## 🟡 短期任务

### 2. 键盘快捷键支持
- [ ] Space: 播放/暂停
- [ ] ←/→: 上一帧/下一帧
- [ ] ↑/↓: 快进/快退
- [ ] Ctrl+S: 保存标注

### 3. 错误处理增强
- [ ] 视频加载失败时的友好提示
- [ ] 数据集为空时的提示
- [ ] 标注保存失败的提示

---

## 🟢 中期任务

### 4. 标注导出功能
- [ ] 导出为 CSV
- [ ] 导出为 Excel
- [ ] 批量导出

### 5. 性能优化
- [ ] 视频预加载/缓存
- [ ] 按需加载相机视图
- [ ] H265解码优化

---

## 🔵 长期任务

### 6. 高级功能
- [ ] 时间轴可视化（显示标注点）
- [ ] 批量标注功能
- [ ] 标注数据统计分析
- [ ] 用户配置管理

---

## 测试检查清单

### 功能测试
- [ ] 启动应用正常
- [ ] 选择视频正常
- [ ] 播放/暂停正常
- [ ] 逐帧控制正常
- [ ] 布局切换正常
- [ ] 跳帧控制正常
- [ ] 添加标注正常
- [ ] 保存标注正常
- [ ] 车辆数据显示正常

### 边界测试
- [ ] 数据集为空
- [ ] 视频加载失败
- [ ] 跳转到首帧/末帧
- [ ] 快速连续操作

---

**最后更新**: 2026-02-02
