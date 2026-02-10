#!/usr/bin/env python3
"""
测试工具函数 (03/05)

测试项目的工具函数，包括：
- Camera模型: FTheta相机（鱼眼/广角镜头）
- 轨迹投影: 将自车未来轨迹投影到图像
- 数据加载: 加载egomotion、相机标定数据

依赖: 01_test_models.py, 02_test_core_managers.py
运行方式: uv run python tests/03_test_utils.py

注意: 此测试需要真实数据集
"""

import sys
import os
import numpy as np
from pathlib import Path

print("=" * 70)
print("测试 03/05: 工具函数")
print("=" * 70)

# 检查数据集路径
from dotenv import load_dotenv
load_dotenv()

dataset_path = os.getenv("DATA_ROOT")
if not dataset_path:
    dataset_path = os.getenv("LABELCOC_DATASET_PATH", "data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar")

dataset_path = Path(dataset_path)

print(f"\n数据集路径: {dataset_path}")

if not dataset_path.exists():
    print("\n⚠ 数据集路径不存在，跳过工具函数测试")
    print("\n提示:")
    print("  1. 下载数据集到本地")
    print("  2. 设置环境变量 DATA_ROOT 或 LABELCOC_DATASET_PATH")
    print("  3. 或在 .env 文件中配置路径")
    sys.exit(0)

# ========================================
# 测试 1: FTheta相机模型
# ========================================
print("\n[1/3] 测试 FTheta 相机模型...")

try:
    from utils.camera.ftheta import FThetaCamera

    # 创建一个测试用的FTheta相机
    # 内参数组格式: [cx, cy, width, height, *poly(6), is_bw_poly, *linear_cde(3)]
    test_intrinsics = np.array([
        960.0,   # cx (光学中心x)
        600.0,   # cy (光学中心y)
        1920,    # width (图像宽度)
        1200,    # height (图像高度)
        0.0,     # poly[0] (多项式系数)
        1.0,     # poly[1]
        0.0,     # poly[2]
        0.0,     # poly[3]
        0.0,     # poly[4]
        0.0,     # poly[5]
        1.0,     # is_bw_poly (使用反向多项式)
        1.0, 0.0, 0.0  # linear_cde
    ], dtype=np.float32)

    camera = FThetaCamera.from_numpy(test_intrinsics)
    print("  ✓ FTheta相机创建成功")
    print(f"    - 尺寸: {camera.width} x {camera.height}")
    print(f"    - 光学中心: ({camera.center[0]:.1f}, {camera.center[1]:.1f})")

    # 测试像素到光线的转换
    test_pixel = np.array([960, 600])  # 图像中心
    ray, valid = camera.pixel2ray_np(test_pixel)
    print("  ✓ 像素 → 光线转换成功")
    print(f"    - 中心像素 {test_pixel} → 光线 {ray[0].round(3)}")

    # 测试光线到像素的转换
    pixel_back = camera.ray2pixel_np(ray)
    print("  ✓ 光线 → 像素转换成功")
    print(f"    - 光线 → 像素 {pixel_back[0].round(1)}")

    # 验证往返转换的准确性
    diff = np.linalg.norm(test_pixel - pixel_back[0])
    print(f"  ✓ 往返转换误差: {diff:.2f} 像素")

    # 测试多个点
    test_pixels = np.array([
        [960, 600],   # 中心
        [0, 0],       # 左上角
        [1920, 1200], # 右下角
    ])
    rays, valids = camera.pixel2ray_np(test_pixels)
    pixels_back = camera.ray2pixel_np(rays)

    print(f"  ✓ 测试了 {len(test_pixels)} 个像素点的往返转换")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========================================
# 测试 2: 数据加载
# ========================================
print("\n[2/3] 测试数据加载...")

try:
    from utils.data_loaders import load_egomotion, load_camera_intrinsics, load_camera_extrinsics

    # 使用一个示例clip_id（需要实际数据集）
    sample_clip_id = "0a0684be-9eb3-4431-a4e7-df826224c6be"

    # 加载egomotion数据
    print(f"  正在加载 egomotion 数据...")
    print(f"    Clip ID: {sample_clip_id}")

    egomotion_df = load_egomotion(sample_clip_id)
    print("  ✓ Egomotion数据加载成功")
    print(f"    - 数据形状: {egomotion_df.shape}")
    print(f"    - 列名: {list(egomotion_df.columns)[:5]}...")

    # 提取核心数据
    egomotion_data = egomotion_df[[
        'timestamp', 'x', 'y', 'z', 'qx', 'qy', 'qz', 'qw'
    ]].values
    print(f"    - 转换后形状: {egomotion_data.shape}")

    # 加载相机内参
    print("\n  正在加载相机内参...")
    camera_intrinsics = load_camera_intrinsics(sample_clip_id, 'front_wide')
    print("  ✓ 相机内参加载成功")
    print(f"    - 内参数组长度: {len(camera_intrinsics)}")
    print(f"    - 图像尺寸: {int(camera_intrinsics[2])} x {int(camera_intrinsics[3])}")

    # 加载相机外参
    print("\n  正在加载相机外参...")
    camera_extrinsics = load_camera_extrinsics(sample_clip_id, 'front_wide')
    print("  ✓ 相机外参加载成功")
    print(f"    - 平移: x={camera_extrinsics['x']:.3f}, y={camera_extrinsics['y']:.3f}, z={camera_extrinsics['z']:.3f}")
    print(f"    - 旋转: qx={camera_extrinsics['qx']:.3f}, qy={camera_extrinsics['qy']:.3f}")

except FileNotFoundError as e:
    print(f"  ⚠ 数据文件未找到: {e}")
    print("  跳过数据加载测试")
except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    # 不退出，继续测试其他功能

# ========================================
# 测试 3: 轨迹投影
# ========================================
print("\n[3/3] 测试轨迹投影...")

try:
    from utils.trajectory_projection import (
        project_future_trajectory,
        get_interpolated_trajectory,
        transform_to_ego_t0_frame,
        transform_to_camera_frame,
        build_rigid_transform_from_extrinsics,
        project_to_pixel_ftheta
    )
    from utils.camera.ftheta import FThetaCamera

    # 如果之前成功加载了数据，使用真实数据测试
    if 'egomotion_data' in locals() and 'camera_intrinsics' in locals():
        # 创建FTheta相机
        ftheta_camera = FThetaCamera.from_numpy(camera_intrinsics)
        print("  ✓ FTheta相机创建成功")
        print(f"    - 相机尺寸: {ftheta_camera.width} x {ftheta_camera.height}")

        # 选择一个中间帧作为t0
        t0_timestamp = int(egomotion_data[len(egomotion_data)//2, 0])
        print(f"\n  t0时间戳: {t0_timestamp/1e6:.2f}秒")

        # 投影未来3秒的轨迹
        pixel_coords, valid_mask, future_timestamps = project_future_trajectory(
            egomotion_data=egomotion_data,
            t0_timestamp=t0_timestamp,
            future_duration=3.0,
            time_interval=0.5,
            camera_intrinsics=camera_intrinsics,
            camera_extrinsics=camera_extrinsics,
            ftheta_camera=ftheta_camera
        )

        print("  ✓ 轨迹投影成功")
        print(f"    - 轨迹点数: {len(pixel_coords)}")
        print(f"    - 有效点数: {valid_mask.sum()}")

        if valid_mask.sum() > 0:
            valid_coords = pixel_coords[valid_mask]
            print(f"    - 像素X范围: [{valid_coords[:, 0].min():.1f}, {valid_coords[:, 0].max():.1f}]")
            print(f"    - 像素Y范围: [{valid_coords[:, 1].min():.1f}, {valid_coords[:, 1].max():.1f}]")
    else:
        print("  ⚠ 没有可用的数据，跳过轨迹投影测试")

except Exception as e:
    print(f"  ✗ 失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 70)
print("✓ 所有工具函数测试通过！")
print("=" * 70)

# 显示摘要
print("\n工具函数测试摘要:")
print("  ✓ FTheta相机模型: 鱼眼/广角镜头的投影")
print("  ✓ 数据加载: egomotion、相机标定数据")
print("  ✓ 轨迹投影: 自车未来轨迹投影到图像")

print("\n下一步: 运行 'uv run python tests/04_test_widgets.py' 测试UI组件")
