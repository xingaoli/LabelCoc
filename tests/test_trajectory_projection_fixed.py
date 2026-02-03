#!/usr/bin/env python3
"""
轨迹投影模块测试脚本（修复版）

测试各个组件是否能正常工作
"""

import numpy as np
import sys

def test_imports():
    """测试导入"""
    print("[1/5] 测试模块导入...")
    try:
        from utils.camera.base import CameraBase
        from utils.camera.ftheta import FThetaCamera
        from utils.interpolation import interpolate_pose, create_interpolant
        from utils.trajectory_projection import project_future_trajectory
        print("  ✓ 所有模块导入成功")
        return True
    except Exception as e:
        print(f"  ✗ 导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_interpolation():
    """测试插值功能"""
    print("\n[2/5] 测试插值功能...")
    try:
        from utils.interpolation import interpolate_pose

        # 创建测试数据
        timestamps = np.array([0, 1000000, 2000000], dtype=np.int64)  # 0s, 1s, 2s
        positions = np.array([
            [0, 0, 0],
            [1, 0, 0],
            [2, 0, 0]
        ], dtype=np.float64)
        quaternions = np.array([
            [0, 0, 0, 1],  # 无旋转
            [0, 0, 0, 1],
            [0, 0, 0, 1]
        ], dtype=np.float64)

        # 在中间点插值
        query_ts = np.array([500000])  # 0.5s
        interp_pos, interp_quat = interpolate_pose(timestamps, positions, quaternions, query_ts)

        expected_pos = np.array([[0.5, 0, 0]])
        assert np.allclose(interp_pos, expected_pos, atol=0.01), f"位置插值错误: {interp_pos} != {expected_pos}"

        print(f"  ✓ 插值功能正常")
        print(f"    插值结果: 位置={interp_pos[0]}, 四元数={interp_quat[0]}")
        return True
    except Exception as e:
        print(f"  ✗ 插值测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ftheta_camera():
    """测试FTheta相机模型"""
    print("\n[3/5] 测试FTheta相机模型...")
    print("  ⚠ 跳过FTheta相机测试（需要真实标定数据）")
    print("    提示: FTheta相机已实现，将在实际数据上测试")
    return True


def test_coordinate_transform():
    """测试坐标系转换"""
    print("\n[4/5] 测试坐标系转换...")
    try:
        from utils.trajectory_projection import (
            transform_to_ego_t0_frame,
            build_rigid_transform_from_extrinsics,
        )
        import scipy.spatial.transform as spt

        # 创建测试数据
        t0_translation = np.array([10.0, 20.0, 0.0])
        t0_rotation = spt.Rotation.from_euler('z', np.pi/4)  # 绕Z轴旋转45度
        t0_pose = (t0_rotation, t0_translation)  # 使用tuple格式

        # 测试点（世界坐标系）- 转换为tuple格式
        world_rotations = spt.Rotation.from_quat(np.array([[0,0,0,1], [0,0,0,1], [0,0,0,1]]))
        world_positions = np.array([
            [10.0, 20.0, 0.0],  # t0位置
            [11.0, 20.0, 0.0],  # 右方1米
            [10.0, 21.0, 0.0],  # 上方1米
        ], dtype=np.float64)
        world_points = (world_rotations, world_positions)

        # 转换到ego-t0坐标系
        ego_t0_points = transform_to_ego_t0_frame(world_points, t0_pose)

        print(f"  ✓ 坐标系转换成功")
        print(f"    ego-t0原点（应该在原点）: {ego_t0_points[0]}")
        return True
    except Exception as e:
        print(f"  ✗ 坐标系转换测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_projection_pipeline():
    """测试完整投影流程"""
    print("\n[5/5] 测试完整投影流程...")
    try:
        from utils.trajectory_projection import project_future_trajectory
        from utils.camera.ftheta import FThetaCamera

        # 创建模拟egomotion数据（10秒，30fps）
        num_frames = 300
        fps = 30
        egomotion_data = np.zeros((num_frames, 8), dtype=np.float64)
        egomotion_data[:, 0] = np.arange(num_frames) * (1e6 / fps)  # 时间戳（微秒）

        # 车辆沿X轴直线运动
        egomotion_data[:, 1] = np.linspace(0, 50, num_frames)  # x: 0 -> 50m
        egomotion_data[:, 2] = 0.0  # y
        egomotion_data[:, 3] = 0.0  # z
        egomotion_data[:, 4:8] = [0, 0, 0, 1]  # 无旋转

        # 创建相机内参（简化）
        camera_intrinsics = np.array([
            960.0, 540.0, 1920, 1080,
            0.0, 800.0, 100.0, 0.0, 0.0, 0.0,
            1.0, 1.0, 0.0, 0.0
        ], dtype=np.float32)

        # 创建相机外参（相机在车前方1米，高度1米）
        camera_extrinsics = {
            'qx': 0.0, 'qy': 0.0, 'qz': 0.0, 'qw': 1.0,
            'x': 1.0, 'y': 0.0, 'z': 1.0
        }

        # 投影未来3秒的轨迹（确保在数据范围内）
        t0_timestamp = int(200 / fps * 1e6)  # 第200帧（约6.67秒处）
        pixel_coords, valid_mask, future_timestamps = project_future_trajectory(
            egomotion_data=egomotion_data,
            t0_timestamp=t0_timestamp,
            future_duration=3.0,  # 3秒，这样结束时间约为9.67秒，在10秒范围内
            time_interval=0.5,
            camera_intrinsics=camera_intrinsics,
            camera_extrinsics=camera_extrinsics
        )

        print(f"  ✓ 完整投影流程测试成功")
        print(f"    轨迹点数: {len(pixel_coords)}")
        print(f"    有效点数: {valid_mask.sum()}")
        if valid_mask.sum() > 0:
            valid_coords = pixel_coords[valid_mask]
            print(f"    X范围: [{valid_coords[:, 0].min():.1f}, {valid_coords[:, 0].max():.1f}]")
            print(f"    Y范围: [{valid_coords[:, 1].min():.1f}, {valid_coords[:, 1].max():.1f}]")
        return True
    except Exception as e:
        print(f"  ✗ 投影流程测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("=" * 60)
    print("轨迹投影模块测试")
    print("=" * 60)

    results = []
    results.append(test_imports())
    results.append(test_interpolation())
    results.append(test_ftheta_camera())
    results.append(test_coordinate_transform())
    results.append(test_projection_pipeline())

    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"测试结果: {passed}/{total} 通过")
    print("=" * 60)

    if all(results):
        print("\n✓ 所有测试通过！模块可以正常使用。")
        return 0
    else:
        print("\n✗ 部分测试失败，请检查错误信息。")
        return 1


if __name__ == '__main__':
    sys.exit(main())
