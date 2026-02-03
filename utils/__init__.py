"""Utility functions for LabelCoc."""

from utils.file_utils import ensure_directory, get_relative_path

# 可选导入 - 如果cv2不可用则跳过
try:
    from utils.video_utils import format_timestamp, get_video_info
    _video_utils_available = True
except ImportError:
    _video_utils_available = False

# 导入轨迹投影相关模块
from utils.camera.base import CameraBase
from utils.camera.ftheta import FThetaCamera
from utils.interpolation import (
    InterpolationMethod,
    create_interpolant,
    interpolate_pose,
    interpolate_rigid_transform
)
from utils.trajectory_projection import (
    get_interpolated_trajectory,
    transform_to_ego_t0_frame,
    build_rigid_transform_from_extrinsics,
    transform_to_camera_frame,
    project_to_pixel_ftheta,
    project_future_trajectory,
    get_trajectory_colors
)

__all__ = [
    "ensure_directory",
    "get_relative_path",
    "CameraBase",
    "FThetaCamera",
    "InterpolationMethod",
    "create_interpolant",
    "interpolate_pose",
    "interpolate_rigid_transform",
    "get_interpolated_trajectory",
    "transform_to_ego_t0_frame",
    "build_rigid_transform_from_extrinsics",
    "transform_to_camera_frame",
    "project_to_pixel_ftheta",
    "project_future_trajectory",
    "get_trajectory_colors",
]

# 如果video_utils可用，也导出它们
if _video_utils_available:
    __all__.extend(["format_timestamp", "get_video_info"])
