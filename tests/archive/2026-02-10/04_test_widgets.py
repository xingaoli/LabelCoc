#!/usr/bin/env python3
"""
测试UI组件 (04/05)

测试项目的UI组件，包括：
- MainWindow: 主窗口
- VideoList: 视频列表组件
- VideoPlayer: 视频播放器
- AnnotationPanel: 标注面板
- DrawingLabel: 绘图标签（轨迹显示）
- MultiCameraPlayer: 多相机播放器
- VehicleDataPanel: 车辆数据面板

依赖: 01-03测试
运行方式: uv run python tests/04_test_widgets.py

注意: 此测试需要GUI环境（X11/Wayland）
"""

import sys
import os

print("=" * 70)
print("测试 04/05: UI组件")
print("=" * 70)

# ========================================
# 测试 1: Qt应用初始化
# ========================================
print("\n[1/6] 测试 Qt 应用初始化...")

try:
    from PySide6.QtWidgets import QApplication

    # 检查显示环境
    display = os.getenv('DISPLAY')
    wayland_display = os.getenv('WAYLAND_DISPLAY')

    if not display and not wayland_display:
        print("  ⚠ 未检测到显示环境 (DISPLAY或WAYLAND_DISPLAY)")
        print("  提示: 如果在远程服务器上，请使用X11转发或SSH -X")
        print("  跳过GUI测试")
        sys.exit(0)

    app = QApplication(sys.argv)
    print("  ✓ QApplication 创建成功")
    print(f"    - 平台名称: {app.platformName()}")
    print(f"    - 样式名称: {app.style().name()}")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========================================
# 测试 2: MainWindow
# ========================================
print("\n[2/6] 测试 MainWindow...")

try:
    from ui.main_window import MainWindow

    window = MainWindow()
    print("  ✓ MainWindow 创建成功")
    print(f"    - 窗口标题: {window.windowTitle()}")
    print(f"    - 最小尺寸: {window.minimumSize().width()} x {window.minimumSize().height()}")

    # 检查关键组件
    assert hasattr(window, 'video_list')
    assert hasattr(window, 'multi_camera_player')
    assert hasattr(window, 'annotation_panel')
    assert hasattr(window, 'vehicle_data_panel')
    print("  ✓ 所有关键组件存在")

    # 检查管理器
    assert hasattr(window, 'annotation_manager')
    assert hasattr(window, 'video_managers')
    assert hasattr(window, 'dataset_scanner')
    print("  ✓ 所有关键管理器存在")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========================================
# 测试 3: VideoList组件
# ========================================
print("\n[3/6] 测试 VideoList 组件...")

try:
    from ui.widgets.video_list import VideoList

    video_list = VideoList()
    print("  ✓ VideoList 组件创建成功")

    # 检查信号
    assert hasattr(video_list, 'video_selected')
    print("  ✓ video_selected 信号存在")

    # 检查方法
    assert hasattr(video_list, 'set_videos')
    assert hasattr(video_list, 'get_selected_video')
    print("  ✓ 所有必要方法存在")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========================================
# 测试 4: AnnotationPanel组件
# ========================================
print("\n[4/6] 测试 AnnotationPanel 组件...")

try:
    from ui.widgets.annotation_panel import AnnotationPanel

    annotation_panel = AnnotationPanel()
    print("  ✓ AnnotationPanel 组件创建成功")

    # 检查信号
    assert hasattr(annotation_panel, 'annotation_added')
    assert hasattr(annotation_panel, 'annotation_removed')
    assert hasattr(annotation_panel, 'jump_to_frame')
    print("  ✓ 所有必要信号存在")

    # 检查方法
    assert hasattr(annotation_panel, 'set_video')
    assert hasattr(annotation_panel, 'update_annotation_list')
    assert hasattr(annotation_panel, 'add_annotation')
    assert hasattr(annotation_panel, 'get_current_annotation')
    print("  ✓ 所有必要方法存在")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========================================
# 测试 5: DrawingLabel组件
# ========================================
print("\n[5/6] 测试 DrawingLabel 组件...")

try:
    from ui.widgets.drawing_label import DrawingLabel
    import numpy as np

    drawing_label = DrawingLabel()
    print("  ✓ DrawingLabel 组件创建成功")

    # 检查方法
    assert hasattr(drawing_label, 'set_pixmap')
    assert hasattr(drawing_label, 'add_trajectory')
    assert hasattr(drawing_label, 'clear_overlays')
    print("  ✓ 所有必要方法存在")

    # 测试轨迹绘制（使用模拟数据）
    test_trajectory = np.array([
        [100, 100],
        [150, 120],
        [200, 150],
        [250, 200],
        [300, 250],
    ], dtype=np.float32)

    drawing_label.add_trajectory(
        test_trajectory,
        config={
            'start_color': (0, 255, 0),
            'end_color': (255, 0, 0),
            'line_width': 3,
            'show_markers': True,
        }
    )
    print("  ✓ 轨迹绘制功能正常")

    drawing_label.clear_overlays()
    print("  ✓ 清除覆盖层功能正常")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========================================
# 测试 6: MultiCameraPlayer组件
# ========================================
print("\n[6/6] 测试 MultiCameraPlayer 组件...")

try:
    from ui.widgets.multi_camera_player import MultiCameraPlayer

    multi_camera_player = MultiCameraPlayer()
    print("  ✓ MultiCameraPlayer 组件创建成功")

    # 检查信号
    assert hasattr(multi_camera_player, 'frame_changed')
    assert hasattr(multi_camera_player, 'layout_changed')
    print("  ✓ 所有必要信号存在")

    # 检查方法
    assert hasattr(multi_camera_player, 'set_layout')
    assert hasattr(multi_camera_player, 'set_videos')
    print("  ✓ 所有必要方法存在")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 70)
print("✓ 所有UI组件测试通过！")
print("=" * 70)

# 显示摘要
print("\nUI组件测试摘要:")
print("  ✓ MainWindow: 主窗口")
print("  ✓ VideoList: 视频列表组件")
print("  ✓ AnnotationPanel: 标注面板")
print("  ✓ DrawingLabel: 绘图标签（轨迹显示）")
print("  ✓ MultiCameraPlayer: 多相机播放器")

print("\n下一步: 运行 'uv run python tests/05_test_integration.py' 测试集成")
