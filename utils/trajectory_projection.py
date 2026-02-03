"""
轨迹投影工具 - 将自车未来轨迹投影到相机图像上

坐标系转换流程:
世界坐标系 -> t0时刻自车坐标系 -> 相机坐标系 -> 像素坐标系
"""

import numpy as np
import scipy.spatial.transform as spt
from typing import Tuple, List
import torch
import pandas as pd

from utils.camera.ftheta import FThetaCamera
from utils.camera.base import CameraBase
from utils.interpolation import interpolate_rigid_transform


def get_interpolated_trajectory(
    egomotion_data,
    query_timestamps: np.ndarray
) -> tuple:
    """
    使用插值获取任意时刻的轨迹位姿

    Args:
        egomotion_data: egomotion数据（DataFrame或numpy数组）
                       DataFrame列: [timestamp, x, y, z, qx, qy, qz, qw]
                       或numpy数组shape (N, 8)
        query_timestamps: 查询时间戳数组，shape (M,) 微秒

    Returns:
        tuple: (rotations, positions)
               - rotations: scipy.spatial.transform.Rotation对象
               - positions: ndarray (M, 3)
    """
    # 处理pandas DataFrame或numpy数组
    if isinstance(egomotion_data, pd.DataFrame):
        timestamps = egomotion_data['timestamp'].values.astype(np.int64)
        positions = egomotion_data[['x', 'y', 'z']].values.astype(np.float64)
        quaternions = egomotion_data[['qx', 'qy', 'qz', 'qw']].values.astype(np.float64)
    else:
        # numpy数组
        timestamps = egomotion_data[:, 0].astype(np.int64)
        positions = egomotion_data[:, 1:4].astype(np.float64)
        quaternions = egomotion_data[:, 4:8].astype(np.float64)

    return interpolate_rigid_transform(timestamps, positions, quaternions, query_timestamps)


def transform_to_ego_t0_frame(
    trajectory_world: tuple,
    t0_pose: tuple
) -> np.ndarray:
    """
    将世界坐标系下的轨迹转换到t0时刻的自车坐标系

    参考官方代码 offload_test.py 的实现

    Args:
        trajectory_world: 世界坐标系下的轨迹 (rotations, positions) tuple
        t0_pose: t0时刻的自车位姿 (rotation, position) tuple

    Returns:
        trajectory_ego_t0: ego-t0坐标系下的轨迹点 (N, 3)
    """
    # 获取t0时刻的位置和旋转
    t0_rotation, t0_translation = t0_pose

    # 计算world到ego-t0的变换（t0旋转的逆）
    world_to_ego_t0_rot = t0_rotation.inv()

    # 提取轨迹位置
    trajectory_rotations, trajectory_positions = trajectory_world

    # 位置变换: local = world2ego @ (world - t0_world)
    trajectory_ego_t0 = world_to_ego_t0_rot.apply(trajectory_positions - t0_translation)

    return trajectory_ego_t0


def build_rigid_transform_from_extrinsics(extrinsics: dict) -> tuple:
    """
    从外参字典构建变换

    Args:
        extrinsics: 外参数据，格式 {'qx', 'qy', 'qz', 'qw', 'x', 'y', 'z'}

    Returns:
        tuple: (rotation, translation)
               - rotation: scipy.spatial.transform.Rotation对象
               - translation: ndarray (3,)
    """
    quaternion = np.array([
        extrinsics['qx'],
        extrinsics['qy'],
        extrinsics['qz'],
        extrinsics['qw']
    ])

    translation = np.array([
        extrinsics['x'],
        extrinsics['y'],
        extrinsics['z']
    ])

    rotation = spt.Rotation.from_quat(quaternion)

    return rotation, translation


def transform_to_camera_frame(
    points_ego_t0: np.ndarray,
    cam2ego_transform: tuple
) -> np.ndarray:
    """
    将ego-t0坐标系转换到相机坐标系

    Args:
        points_ego_t0: ego-t0坐标系下的点 (N, 3)
        cam2ego_transform: 相机到自车的变换 (rotation, translation) tuple

    Returns:
        points_camera: 相机坐标系下的点 (N, 3)
    """
    # cam2ego表示从相机坐标系到ego坐标系的变换
    # 我们需要从ego到相机的变换，所以用逆变换
    cam2ego_rotation, cam2ego_translation = cam2ego_transform

    # 计算逆变换
    ego_to_cam_rotation = cam2ego_rotation.inv()
    ego_to_cam_translation = -ego_to_cam_rotation.apply(cam2ego_translation)

    # 应用变换: points_camera = R_inv * (points_ego_t0 - t)
    points_camera = ego_to_cam_rotation.apply(points_ego_t0 - cam2ego_translation)

    return points_camera


def project_to_pixel_ftheta(
    points_camera: np.ndarray,
    ftheta_camera: FThetaCamera,
    check_validity: bool = True
) -> Tuple[np.ndarray, np.ndarray]:
    """
    使用FTheta模型将相机坐标系下的点投影到像素坐标

    Args:
        points_camera: 相机坐标系下的点 (N, 3)
        ftheta_camera: FTheta相机实例
        check_validity: 是否检查点在相机前方

    Returns:
        pixel_coords: 像素坐标 (N, 2)
        valid_mask: 有效点掩码 (N,) - z>0且在FOV内的点
    """
    # 投影到像素坐标
    pixel_coords = ftheta_camera.ray2pixel_np(points_camera)

    # 检查有效性
    if check_validity:
        valid_mask = np.zeros(len(points_camera), dtype=bool)

        # 检查点是否在相机前方 (z > 0)
        in_front = points_camera[:, 2] > 0

        # 检查是否在图像范围内
        in_image = (
            (pixel_coords[:, 0] >= 0) &
            (pixel_coords[:, 0] < ftheta_camera.width) &
            (pixel_coords[:, 1] >= 0) &
            (pixel_coords[:, 1] < ftheta_camera.height)
        )

        valid_mask = in_front & in_image

        return pixel_coords, valid_mask

    return pixel_coords, np.ones(len(points_camera), dtype=bool)


def project_future_trajectory(
    egomotion_data: np.ndarray,
    t0_timestamp: int,
    future_duration: float = 5.0,
    time_interval: float = 0.1,
    camera_intrinsics: np.ndarray = None,
    camera_extrinsics: dict = None,
    ftheta_camera: FThetaCamera = None
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    完整的轨迹投影流程：世界坐标 -> ego-t0 -> 相机 -> 像素

    Args:
        egomotion_data: egomotion数据 (N, 8) [timestamp, x, y, z, qx, qy, qz, qw]
        t0_timestamp: t0时刻的时间戳（微秒）
        future_duration: 未来轨迹时长（秒）
        time_interval: 轨迹点时间间隔（秒）
        camera_intrinsics: 相机内参数组（可选，如果已提供ftheta_camera则不需要）
        camera_extrinsics: 相机外参字典（可选，如果已提供ftheta_camera则不需要）
        ftheta_camera: 已初始化的FTheta相机实例（可选）

    Returns:
        pixel_coords: 投影的像素坐标 (M, 2)
        valid_mask: 有效点掩码 (M,)
        future_timestamps: 未来时间戳 (M,)
    """
    # 1. 计算未来轨迹时间戳
    future_offsets_sec = np.arange(time_interval, future_duration + time_interval, time_interval)
    future_timestamps = t0_timestamp + (future_offsets_sec * 1_000_000).astype(np.int64)

    # 2. 插值获取未来轨迹位姿（世界坐标系）
    future_poses_world = get_interpolated_trajectory(egomotion_data, future_timestamps)

    # 3. 获取t0时刻的位姿
    t0_pose_result = get_interpolated_trajectory(egomotion_data, np.array([t0_timestamp]))
    # 提取单个元素的旋转和平移
    t0_rotation = t0_pose_result[0]
    t0_translation = t0_pose_result[1].reshape(-1)  # 确保是1D数组
    t0_pose = (t0_rotation, t0_translation)

    # 4. 转换到t0时刻ego坐标系
    future_positions_ego_t0 = transform_to_ego_t0_frame(future_poses_world, t0_pose)

    # 5. 转换到相机坐标系
    if camera_extrinsics is not None:
        cam2ego = build_rigid_transform_from_extrinsics(camera_extrinsics)
    else:
        raise ValueError("必须提供camera_extrinsics")

    future_positions_camera = transform_to_camera_frame(future_positions_ego_t0, cam2ego)

    # 6. 投影到像素坐标
    if ftheta_camera is None:
        if camera_intrinsics is None:
            raise ValueError("必须提供camera_intrinsics或ftheta_camera")
        ftheta_camera = FThetaCamera.from_numpy(camera_intrinsics)

    pixel_coords, valid_mask = project_to_pixel_ftheta(future_positions_camera, ftheta_camera)

    return pixel_coords, valid_mask, future_timestamps


def get_trajectory_colors(num_points: int, color_start: Tuple[int, int, int] = (0, 255, 0),
                          color_end: Tuple[int, int, int] = (255, 0, 0)) -> np.ndarray:
    """
    生成轨迹点的渐变颜色

    Args:
        num_points: 轨迹点数量
        color_start: 起始颜色 (R, G, B)
        color_end: 结束颜色 (R, G, B)

    Returns:
        colors: 颜色数组 (num_points, 3)，范围[0, 255]
    """
    colors = np.zeros((num_points, 3), dtype=np.uint8)

    for i in range(3):
        colors[:, i] = np.linspace(color_start[i], color_end[i], num_points).astype(np.uint8)

    return colors
