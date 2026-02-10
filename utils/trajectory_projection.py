"""
轨迹投影工具 - 将自车未来轨迹投影到相机图像上

坐标系转换流程:
世界坐标系 -> t0时刻自车坐标系 -> 相机坐标系 -> 像素坐标系

Note: Corrected egomotion data is time-aligned with camera frames (10Hz).
Direct frame indexing is used instead of interpolation.
"""

import numpy as np
import scipy.spatial.transform as spt
from typing import Tuple
import pandas as pd

from utils.camera.ftheta import FThetaCamera


def transform_to_ego_t0_frame(
    trajectory_world: tuple,
    t0_pose: tuple
) -> np.ndarray:
    """
    将世界坐标系下的轨迹转换到t0时刻的自车坐标系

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
    egomotion_data: np.ndarray | pd.DataFrame,
    t0_frame_number: int,
    future_duration: float = 6.0,
    time_interval: float = 0.1,
    camera_intrinsics: np.ndarray = None,
    camera_extrinsics: dict = None,
    ftheta_camera: FThetaCamera = None
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    完整的轨迹投影流程：世界坐标 -> ego-t0 -> 相机 -> 像素

    Args:
        egomotion_data: egomotion数据
            - DataFrame: columns [timestamp, x, y, z, qx, qy, qz, qw]
            - ndarray: shape (N, 8) [timestamp, x, y, z, qx, qy, qz, qw]
        t0_frame_number: t0时刻的帧号 (0-indexed)
        future_duration: 未来轨迹时长（秒）
        time_interval: 轨迹点时间间隔（秒），应与数据采样率匹配 (0.1s = 10Hz)
        camera_intrinsics: 相机内参数组（可选，如果已提供ftheta_camera则不需要）
        camera_extrinsics: 相机外参字典（必须）
        ftheta_camera: 已初始化的FTheta相机实例（可选）

    Returns:
        pixel_coords: 投影的像素坐标 (M, 2)
        valid_mask: 有效点掩码 (M,)
        future_timestamps: 未来时间戳 (M,)
    """
    # Convert DataFrame to numpy if needed
    if isinstance(egomotion_data, pd.DataFrame):
        egomotion_array = egomotion_data[['timestamp', 'x', 'y', 'z', 'qx', 'qy', 'qz', 'qw']].values
    else:
        egomotion_array = egomotion_data

    # Calculate number of future frames
    # At 10Hz with 0.1s interval, we get 1 point per interval
    num_future_points = int(future_duration / time_interval)

    # Calculate future frame indices (t0_frame + 1, t0_frame + 2, ...)
    future_frame_indices = np.arange(
        t0_frame_number + 1,
        t0_frame_number + num_future_points + 1
    )

    # Filter indices that are within data bounds
    max_frame = len(egomotion_array) - 1
    valid_indices = future_frame_indices[future_frame_indices <= max_frame]
    valid_indices = valid_indices[valid_indices >= 0]

    if len(valid_indices) == 0:
        # No valid future frames
        return (
            np.zeros((0, 2), dtype=np.float64),
            np.zeros(0, dtype=bool),
            np.zeros(0, dtype=np.int64)
        )

    # Extract future poses by direct indexing (no interpolation needed)
    future_poses = egomotion_array[valid_indices]
    future_timestamps = future_poses[:, 0].astype(np.int64)
    future_positions = future_poses[:, 1:4].astype(np.float64)
    future_quats = future_poses[:, 4:8].astype(np.float64)
    future_rotations = spt.Rotation.from_quat(future_quats)

    # Extract t0 pose by direct indexing
    if t0_frame_number < 0 or t0_frame_number >= len(egomotion_array):
        return (
            np.zeros((0, 2), dtype=np.float64),
            np.zeros(0, dtype=bool),
            np.zeros(0, dtype=np.int64)
        )

    t0_pose_data = egomotion_array[t0_frame_number]
    t0_timestamp = t0_pose_data[0]
    t0_position = t0_pose_data[1:4].astype(np.float64)
    t0_quat = t0_pose_data[4:8].astype(np.float64)
    t0_rotation = spt.Rotation.from_quat(t0_quat)
    t0_pose = (t0_rotation, t0_position)

    # Transform to ego-t0 coordinate system
    future_positions_ego_t0 = transform_to_ego_t0_frame(
        (future_rotations, future_positions), t0_pose
    )

    # Transform to camera coordinate system
    if camera_extrinsics is not None:
        cam2ego = build_rigid_transform_from_extrinsics(camera_extrinsics)
    else:
        raise ValueError("camera_extrinsics is required")

    future_positions_camera = transform_to_camera_frame(future_positions_ego_t0, cam2ego)

    # Project to pixel coordinates
    if ftheta_camera is None:
        if camera_intrinsics is None:
            raise ValueError("Either camera_intrinsics or ftheta_camera is required")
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
