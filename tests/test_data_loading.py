#!/usr/bin/env python3
"""
测试数据加载功能
"""

import sys
import numpy as np

def test_data_loading():
    """测试真实数据加载"""
    print("=" * 60)
    print("测试数据加载功能")
    print("=" * 60)

    try:
        from utils.data_loaders import load_egomotion, load_camera_intrinsics, load_camera_extrinsics
        clip_id = "0a0684be-9eb3-4431-a4e7-df826224c6be"

        print(f"\n[1/4] 加载egomotion数据...")
        print(f"  Clip ID: {clip_id}")

        egomotion_df = load_egomotion(clip_id)
        print(f"  ✓ Egomotion数据加载成功")
        print(f"    数据形状: {egomotion_df.shape}")
        print(f"    列名: {list(egomotion_df.columns)}")
        print(f"    时间戳范围: {egomotion_df.iloc[0, 0]/1e6:.2f}s - {egomotion_df.iloc[-1, 0]/1e6:.2f}s")

        # 转换为需要的格式
        egomotion_data = egomotion_df[[
            'timestamp', 'x', 'y', 'z', 'qx', 'qy', 'qz', 'qw'
        ]].values
        print(f"    转换后形状: {egomotion_data.shape}")

        print(f"\n[2/4] 加载相机内参...")
        camera_intrinsics = load_camera_intrinsics(clip_id, 'front_wide')
        print(f"  ✓ 相机内参加载成功")
        print(f"    内参数组: {camera_intrinsics}")

        print(f"\n[3/4] 加载相机外参...")
        camera_extrinsics = load_camera_extrinsics(clip_id, 'front_wide')
        print(f"  ✓ 相机外参加载成功")
        print(f"    外参: {camera_extrinsics}")

        print(f"\n[4/4] 测试轨迹投影...")
        from utils.trajectory_projection import project_future_trajectory
        from utils.camera.ftheta import FThetaCamera

        # 创建FTheta相机
        ftheta_camera = FThetaCamera.from_numpy(camera_intrinsics)
        print(f"  ✓ FTheta相机创建成功")
        print(f"    相机尺寸: {ftheta_camera.width} x {ftheta_camera.height}")

        # 选择一个中间帧作为t0
        t0_timestamp = int(egomotion_data[len(egomotion_data)//2, 0])
        print(f"  t0时间戳: {t0_timestamp/1e6:.2f}秒")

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

        print(f"  ✓ 轨迹投影成功")
        print(f"    轨迹点数: {len(pixel_coords)}")
        print(f"    有效点数: {valid_mask.sum()}")

        if valid_mask.sum() > 0:
            valid_coords = pixel_coords[valid_mask]
            print(f"    像素X范围: [{valid_coords[:, 0].min():.1f}, {valid_coords[:, 0].max():.1f}]")
            print(f"    像素Y范围: [{valid_coords[:, 1].min():.1f}, {valid_coords[:, 1].max():.1f}]")

        print("\n" + "=" * 60)
        print("✓ 所有测试通过！")
        print("=" * 60)
        return True

    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        print("\n" + "=" * 60)
        return False


if __name__ == '__main__':
    success = test_data_loading()
    sys.exit(0 if success else 1)
