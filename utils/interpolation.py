"""
时间插值工具
Copyright (c) 2025 NVIDIA CORPORATION & AFFILIATES
SPDX-License-Identifier: MIT

提供对向量和旋转的插值功能
"""

import enum
from typing import Callable
import numpy as np
import numpy.typing as npt
import scipy.interpolate as spi
import scipy.spatial.transform as spt


class InterpolationMethod(enum.StrEnum):
    """支持的插值方法"""
    LINEAR = "linear"
    CUBIC_SPLINE = "cubic_spline"
    SLERP = "slerp"
    ROTATION_SPLINE = "rotation_spline"


def create_interpolant(
    interpolation_method: InterpolationMethod,
    timestamps: npt.NDArray[np.int64],
    values: npt.ArrayLike | spt.Rotation,
) -> Callable[[npt.ArrayLike], npt.NDArray[np.floating] | spt.Rotation]:
    """
    创建插值函数（不允许外推）

    Args:
        interpolation_method: 插值方法
        timestamps: 时间戳数组
        values: 要插值的值

    Returns:
        插值函数
    """
    if interpolation_method == InterpolationMethod.LINEAR:
        if not isinstance(values, np.ndarray):
            raise ValueError(f"LINEAR插值要求values是NDArray，得到 {type(values)}")
        linear = spi.make_interp_spline(timestamps, values, k=1)
        linear.extrapolate = False
        return linear

    elif interpolation_method == InterpolationMethod.CUBIC_SPLINE:
        if not isinstance(values, np.ndarray):
            raise ValueError(f"CUBIC_SPLINE插值要求values是NDArray，得到 {type(values)}")
        return spi.CubicSpline(timestamps, values, extrapolate=False)

    elif interpolation_method == InterpolationMethod.SLERP:
        if not isinstance(values, spt.Rotation):
            raise ValueError(f"SLERP插值要求values是Rotation，得到 {type(values)}")
        return spt.Slerp(timestamps, values)

    elif interpolation_method == InterpolationMethod.ROTATION_SPLINE:
        if not isinstance(values, spt.Rotation):
            raise ValueError(f"ROTATION_SPLINE插值要求values是Rotation，得到 {type(values)}")
        return spt.RotationSpline(timestamps, values)

    raise ValueError(f"未知的插值方法 {interpolation_method=}")


def interpolate_pose(timestamps: npt.NDArray[np.int64],
                     positions: npt.NDArray[np.floating],
                     quaternions: npt.NDArray[np.floating],
                     query_timestamps: npt.ArrayLike):
    """
    插值位姿（位置和旋转）

    Args:
        timestamps: 原始时间戳 (N,) 微秒
        positions: 位置数组 (N, 3)
        quaternions: 四元数数组 (N, 4) [qx, qy, qz, qw]
        query_timestamps: 查询时间戳

    Returns:
        interpolated_positions: 插值后的位置 (M, 3)
        interpolated_quats: 插值后的四元数 (M, 4)
    """
    # 位置使用三次样条插值
    pos_interp = create_interpolant(
        InterpolationMethod.CUBIC_SPLINE,
        timestamps,
        positions
    )

    # 旋转使用SLERP插值
    rot_interp = create_interpolant(
        InterpolationMethod.SLERP,
        timestamps,
        spt.Rotation.from_quat(quaternions)
    )

    # 执行插值
    interpolated_positions = pos_interp(query_timestamps)
    interpolated_rotations = rot_interp(query_timestamps)

    return interpolated_positions, interpolated_rotations.as_quat()


def interpolate_rigid_transform(timestamps: npt.NDArray[np.int64],
                                positions: npt.NDArray[np.floating],
                                quaternions: npt.NDArray[np.floating],
                                query_timestamps: npt.ArrayLike):
    """
    插值位姿（包含位置和旋转）

    Args:
        timestamps: 原始时间戳 (N,) 微秒
        positions: 位置数组 (N, 3)
        quaternions: 四元数数组 (N, 4) [qx, qy, qz, qw]
        query_timestamps: 查询时间戳

    Returns:
        tuple: (interpolated_rotations, interpolated_positions)
               - interpolated_rotations: Rotation对象或Rotation数组
               - interpolated_positions: ndarray (M, 3)
    """
    # 插值位置和旋转
    interp_positions, interp_quats = interpolate_pose(
        timestamps, positions, quaternions, query_timestamps
    )

    # 构造Rotation对象
    interp_rotations = spt.Rotation.from_quat(interp_quats)

    return interp_rotations, interp_positions
