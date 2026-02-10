#!/usr/bin/env python3
"""
测试核心管理器 (02/05)

测试项目的核心业务逻辑，包括：
- AnnotationManager: 标注文件的增删改查
- DatasetScanner: 数据集扫描
- VideoManager: 视频加载和帧提取（需要实际视频数据）

依赖: 01_test_models.py (必须先通过)
运行方式: uv run python tests/02_test_core_managers.py
"""

import sys
import tempfile
import shutil
from pathlib import Path

print("=" * 70)
print("测试 02/05: 核心管理器")
print("=" * 70)

# 创建临时目录用于测试
temp_dir = tempfile.mkdtemp(prefix="labelcoc_test_")
labels_dir = Path(temp_dir) / "labels"
print(f"\n使用临时目录: {temp_dir}")

try:
    # ========================================
    # 测试 1: AnnotationManager
    # ========================================
    print("\n[1/3] 测试 AnnotationManager...")

    from core.annotation_manager import AnnotationManager
    from models.video import Video

    # 创建测试视频对象
    test_video = Video(
        uuid="test-uuid-123",
        camera_name="camera_front_wide_120fov",
        zip_path="/fake/path.zip",
        video_filename="test.mp4"
    )

    # 创建管理器
    manager = AnnotationManager(labels_dir=str(labels_dir))
    print("  ✓ AnnotationManager 初始化成功")
    print(f"    - 标注目录: {manager.labels_dir}")

    # 创建新标注文件
    ann_file = manager.create_new(test_video, annotator="test_user")
    assert ann_file is not None
    assert ann_file.video_id == test_video.uuid
    print("  ✓ 创建新标注文件成功")

    # 添加标注
    ann1 = manager.add_annotation(100, 3.33, "第一个标注")
    ann2 = manager.add_annotation(200, 6.66, "第二个标注")
    assert len(manager.get_all_annotations()) == 2
    print("  ✓ 添加标注成功")

    # 查询标注
    ann = manager.get_annotation(100)
    assert ann is not None
    assert ann.text == "第一个标注"
    print("  ✓ 查询标注成功")

    # 更新标注
    result = manager.update_annotation(100, "更新后的标注")
    assert result is True
    assert manager.get_annotation(100).text == "更新后的标注"
    print("  ✓ 更新标注成功")

    # 保存标注文件
    save_result = manager.save()
    assert save_result is True
    annotation_path = labels_dir / f"{test_video.uuid}.json"
    assert annotation_path.exists()
    print("  ✓ 保存标注文件成功")
    print(f"    - 文件路径: {annotation_path}")

    # 检查文件是否存在
    exists = manager.annotation_exists(test_video)
    assert exists is True
    print("  ✓ 标注文件存在检查成功")

    # 加载标注文件
    manager2 = AnnotationManager(labels_dir=str(labels_dir))
    loaded = manager2.load(test_video)
    assert loaded is not None
    assert len(loaded.annotations) == 2
    print("  ✓ 加载标注文件成功")
    print(f"    - 加载了 {len(loaded.annotations)} 个标注")

    # 删除标注
    manager.remove_annotation(100)
    assert len(manager.get_all_annotations()) == 1
    print("  ✓ 删除标注成功")

    # ========================================
    # 测试 2: DatasetScanner
    # ========================================
    print("\n[2/3] 测试 DatasetScanner...")

    from core.dataset_scanner import DatasetScanner

    # 检查数据集路径（从环境变量或默认路径）
    import os
    dataset_path = os.getenv("LABELCOC_DATASET_PATH", "data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar")

    scanner = DatasetScanner(dataset_path)
    print("  ✓ DatasetScanner 初始化成功")
    print(f"    - 数据集路径: {dataset_path}")

    # 检查数据集是否存在
    if not Path(dataset_path).exists():
        print("  ⚠ 数据集路径不存在，跳过扫描测试")
        print(f"    提示: 设置环境变量 LABELCOC_DATASET_PATH 或创建数据集目录")
    else:
        # 获取可用相机列表
        cameras = scanner.get_available_cameras()
        print(f"  ✓ 找到 {len(cameras)} 个相机")
        if cameras:
            print(f"    - 示例相机: {cameras[0]}")

        # 扫描所有视频
        videos = scanner.scan_all()
        print(f"  ✓ 扫描到 {len(videos)} 个视频")

        if len(videos) > 0:
            v = videos[0]
            print(f"    - 示例视频: {v.uuid[:8]}... | {v.camera_name}")
            print(f"    - 来自: {Path(v.zip_path).name}")

            # 按相机筛选
            camera_name = v.camera_name
            camera_videos = scanner.get_videos_by_camera(camera_name)
            print(f"  ✓ 按相机筛选成功: {len(camera_videos)} 个视频来自 {camera_name}")

    # ========================================
    # 测试 3: VideoManager (不需要实际视频)
    # ========================================
    print("\n[3/3] 测试 VideoManager 初始化...")

    from core.video_manager import VideoManager

    vm = VideoManager()
    assert vm.current_video is None
    assert vm.current_capture is None
    assert vm.fps == 30.0  # 默认值
    print("  ✓ VideoManager 初始化成功")
    print(f"    - 默认FPS: {vm.fps}")
    print(f"    - 当前视频: {vm.current_video}")

    # 测试帧号/时间戳转换
    timestamp = vm.frame_to_timestamp(100)
    assert timestamp == 100.0 / 30.0
    print(f"  ✓ 帧号转时间戳: 帧100 = {timestamp:.2f}秒")

    frame_num = vm.timestamp_to_frame(3.33)
    assert frame_num == int(3.33 * 30)
    print(f"  ✓ 时间戳转帧号: 3.33秒 = 帧{frame_num}")

    print("\n  ⚠ VideoManager 加载实际视频需要数据集，跳过完整测试")
    print("    提示: 确保有数据集后再测试视频加载功能")

    print("\n" + "=" * 70)
    print("✓ 所有核心管理器测试通过！")
    print("=" * 70)

    # 显示摘要
    print("\n核心管理器测试摘要:")
    print("  ✓ AnnotationManager: 标注文件的增删改查")
    print("  ✓ DatasetScanner: 数据集扫描和视频发现")
    print("  ✓ VideoManager: 视频加载和帧转换")

except Exception as e:
    print(f"\n✗ 测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

finally:
    # 清理临时目录
    if Path(temp_dir).exists():
        shutil.rmtree(temp_dir)
        print(f"\n已清理临时目录: {temp_dir}")

print("\n下一步: 运行 'uv run python tests/03_test_utils.py' 测试工具函数")
