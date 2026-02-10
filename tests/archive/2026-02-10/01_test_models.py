#!/usr/bin/env python3
"""
测试数据模型 (01/05)

这是最基础的测试，不依赖任何其他模块。
测试数据模型的基本功能，包括：
- Annotation 模型
- Video 模型
- 数据序列化/反序列化

运行方式: uv run python tests/01_test_models.py
"""

import sys
from datetime import datetime

print("=" * 70)
print("测试 01/05: 数据模型")
print("=" * 70)

# ========================================
# 测试 1: Annotation 模型
# ========================================
print("\n[1/4] 测试 Annotation 模型...")

try:
    from models.annotation import Annotation

    # 创建标注对象
    annotation = Annotation(
        frame_number=100,
        timestamp=3.33,
        text="测试标注文本"
    )

    print("  ✓ Annotation 创建成功")
    print(f"    - 帧号: {annotation.frame_number}")
    print(f"    - 时间戳: {annotation.timestamp}s")
    print(f"    - 文本: {annotation.text}")
    print(f"    - 创建时间: {annotation.created_at}")

    # 测试序列化
    ann_dict = annotation.to_dict()
    print("  ✓ 序列化成功")
    print(f"    - 字典键: {list(ann_dict.keys())}")

    # 测试反序列化
    annotation2 = Annotation.from_dict(ann_dict)
    assert annotation2.frame_number == annotation.frame_number
    assert annotation2.timestamp == annotation.timestamp
    assert annotation2.text == annotation.text
    print("  ✓ 反序列化成功")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========================================
# 测试 2: AnnotationFile 模型
# ========================================
print("\n[2/4] 测试 AnnotationFile 模型...")

try:
    from models.annotation import AnnotationFile

    # 创建标注文件对象
    ann_file = AnnotationFile(
        video_id="test-uuid-123",
        camera_name="camera_front_wide_120fov",
        video_path="/fake/path.zip",
        annotator="test_user"
    )

    print("  ✓ AnnotationFile 创建成功")
    print(f"    - 视频ID: {ann_file.video_id}")
    print(f"    - 相机名: {ann_file.camera_name}")
    print(f"    - 标注者: {ann_file.annotator}")

    # 添加标注
    ann1 = ann_file.add_annotation(100, 3.33, "第一个标注")
    ann2 = ann_file.add_annotation(200, 6.66, "第二个标注")
    print(f"  ✓ 添加了 {len(ann_file.annotations)} 个标注")

    # 查询标注
    ann = ann_file.get_annotation(100)
    assert ann is not None
    assert ann.text == "第一个标注"
    print("  ✓ 按帧号查询成功")

    # 范围查询
    anns_in_range = ann_file.get_annotations_in_range(50, 150)
    assert len(anns_in_range) == 1
    print("  ✓ 范围查询成功")

    # 删除标注
    result = ann_file.remove_annotation(100)
    assert result is True
    assert len(ann_file.annotations) == 1
    print("  ✓ 删除标注成功")

    # 序列化
    file_dict = ann_file.to_dict()
    print("  ✓ AnnotationFile 序列化成功")

    # 反序列化
    ann_file2 = AnnotationFile.from_dict(file_dict)
    assert ann_file2.video_id == ann_file.video_id
    assert len(ann_file2.annotations) == len(ann_file.annotations)
    print("  ✓ AnnotationFile 反序列化成功")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========================================
# 测试 3: Video 模型
# ========================================
print("\n[3/4] 测试 Video 模型...")

try:
    from models.video import Video

    # 创建视频对象
    video = Video(
        uuid="test-uuid-456",
        camera_name="camera_front_wide_120fov",
        zip_path="/fake/path.zip",
        video_filename="test-uuid-456.camera_front_wide_120fov.mp4"
    )

    print("  ✓ Video 创建成功")
    print(f"    - UUID: {video.uuid}")
    print(f"    - 相机名: {video.camera_name}")
    print(f"    - 压缩包路径: {video.zip_path}")
    print(f"    - 视频文件: {video.video_filename}")

    # 测试属性
    assert video.annotation_filename == "test-uuid-456.json"
    print(f"  ✓ 标注文件名: {video.annotation_filename}")

    print(f"  ✓ 标注路径: {video.annotation_path}")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========================================
# 测试 4: Video.from_zip_contents (高级功能)
# ========================================
print("\n[4/4] 测试 Video.from_zip_contents...")

try:
    from models.video import Video

    # 模拟zip文件内容
    zip_path = "/data/test.zip"
    filenames = [
        "abc-123.camera_front_wide_120fov.mp4",
        "abc-123.camera_front_wide_120fov.timestamps.parquet",
        "def-456.camera_front_narrow_40fov.mp4",
        "def-456.camera_front_narrow_40fov.blurred_boxes.parquet",
        "invalid-file.mp4",  # 这个会被忽略
    ]

    videos = Video.from_zip_contents(zip_path, filenames)

    print(f"  ✓ 从zip内容创建了 {len(videos)} 个Video对象")

    if len(videos) > 0:
        v = videos[0]
        print(f"    - 示例: {v.uuid} | {v.camera_name}")
        print(f"    - 视频文件: {v.video_filename}")
        print(f"    - 时间戳文件: {v.timestamps_filename}")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 70)
print("✓ 所有数据模型测试通过！")
print("=" * 70)
print("\n下一步: 运行 'uv run python tests/02_test_core_managers.py' 测试核心管理器")
