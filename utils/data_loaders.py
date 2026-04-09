"""
数据加载工具 - 加载egomotion、相机标定和视频数据
"""

import os
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

# 数据根目录（从环境变量读取）
DATA_ROOT = Path(os.getenv("DATA_ROOT", "/home/xingao/data/PhysicalAI-Autonomous-Vehicles-base-wo-lidar-radar"))

# 标注目录（从环境变量读取，默认为 DATA_ROOT/labels）
LABELS_DIR = Path(os.getenv("LABELS_DIR", DATA_ROOT / "labels"))


def load_egomotion(clip_id: str, egomotion_dir: Path = None) -> pd.DataFrame:
    """
    加载egomotion数据（从corrected目录，已与camera帧对齐）

    Args:
        clip_id: 视频clip的ID
        egomotion_dir: 自定义egomotion目录。如果为None，使用默认DATA_ROOT/labels/egomotion_corrected

    Returns:
        DataFrame with columns: [timestamp, x, y, z, qx, qy, qz, qw, vx, vy, vz, ax, ay, az, curvature]
    """
    import zipfile
    from io import BytesIO

    if egomotion_dir is None:
        egomotion_dir = DATA_ROOT / "labels" / "egomotion_corrected"

    # 查找包含该clip_id的zip文件
    zip_files = list(egomotion_dir.glob("egomotion.chunk_*.zip"))

    target_filename = f"{clip_id}.egomotion.parquet"

    for zip_file in zip_files:
        try:
            with zipfile.ZipFile(zip_file, 'r') as zf:
                if target_filename in zf.namelist():
                    # 从zip中读取parquet文件
                    with zf.open(target_filename) as f:
                        df = pd.read_parquet(BytesIO(f.read()))
                    return df
        except Exception as e:
            print(f"Warning: Error reading {zip_file}: {e}")
            continue

    raise FileNotFoundError(f"找不到egomotion数据，clip_id: {clip_id}")


def load_camera_intrinsics(clip_id: str, camera_name: str = 'front_wide') -> np.ndarray:
    """
    加载相机内参（FTheta模型）

    Args:
        clip_id: 视频clip的ID
        camera_name: 相机名称 (front_wide, front_narrow, etc.)

    Returns:
        内参数组: [cx, cy, width, height, poly(6), is_bw_poly, linear_c, linear_d, linear_e]
    """
    intrinsics_dir = DATA_ROOT / "calibration" / "camera_intrinsics"

    # 映射相机名称
    camera_mapping = {
        'front_wide': 'camera_front_wide_120fov',
        'front_narrow': 'camera_front_tele_30fov',
        'left': 'camera_cross_left_120fov',
        'right': 'camera_cross_right_120fov',
        'rear_left': 'camera_rear_left_70fov',
        'rear_right': 'camera_rear_right_70fov',
    }

    actual_camera_name = camera_mapping.get(camera_name, camera_name)

    # 遍历所有chunk文件查找目标clip
    for chunk_file in intrinsics_dir.glob("camera_intrinsics.chunk_*.parquet"):
        try:
            df = pd.read_parquet(chunk_file)

            # 检查索引是否包含clip_id
            if clip_id in df.index.get_level_values('clip_id').unique():
                # 获取该clip的数据
                try:
                    row = df.loc[(clip_id, actual_camera_name)]
                except KeyError:
                    # 如果指定的相机不存在，列出可用的相机
                    available_cameras = df.loc[clip_id].index.get_level_values('camera_name').unique()
                    raise ValueError(
                        f"相机 '{actual_camera_name}' 不存在。"
                        f"clip_id '{clip_id}' 可用的相机: {list(available_cameras)}"
                    )

                # 提取内参数组
                cx = row['cx']
                cy = row['cy']
                width = int(row['width'])
                height = int(row['height'])

                # 使用bw_poly作为参考多项式（5个系数）
                bw_poly = [row[f'bw_poly_{i}'] for i in range(5)]
                # 如果需要6个系数，可以添加第6个（通常为0）
                bw_poly.append(0.0)

                intrinsics = np.array([
                    cx, cy, width, height,
                    *bw_poly,  # poly(6)
                    1.0,  # is_bw_poly (True)
                    1.0, 0.0, 0.0  # linear_cde
                ], dtype=np.float32)

                return intrinsics

        except Exception:
            # 继续尝试下一个chunk
            continue

    raise FileNotFoundError(f"找不到相机内参，clip_id: {clip_id}, camera: {camera_name}")


def load_camera_extrinsics(clip_id: str, camera_name: str = 'front_wide') -> Dict[str, float]:
    """
    加载相机外参（cam2ego变换）

    Args:
        clip_id: 视频clip的ID
        camera_name: 相机名称

    Returns:
        外参字典: {qx, qy, qz, qw, x, y, z}
    """
    extrinsics_dir = DATA_ROOT / "calibration" / "sensor_extrinsics"

    # 映射相机名称
    camera_mapping = {
        'front_wide': 'camera_front_wide_120fov',
        'front_narrow': 'camera_front_tele_30fov',
        'left': 'camera_cross_left_120fov',
        'right': 'camera_cross_right_120fov',
        'rear_left': 'camera_rear_left_70fov',
        'rear_right': 'camera_rear_right_70fov',
    }

    actual_sensor_name = camera_mapping.get(camera_name, camera_name)

    # 遍历所有chunk文件查找目标clip
    for chunk_file in extrinsics_dir.glob("sensor_extrinsics.chunk_*.parquet"):
        try:
            df = pd.read_parquet(chunk_file)

            # 检查索引是否包含clip_id
            if clip_id in df.index.get_level_values('clip_id').unique():
                # 获取该传感器的数据
                try:
                    row = df.loc[(clip_id, actual_sensor_name)]
                except KeyError:
                    # 如果指定的传感器不存在，列出可用的传感器
                    available_sensors = df.loc[clip_id].index.get_level_values('sensor_name').unique()
                    raise ValueError(
                        f"传感器 '{actual_sensor_name}' 不存在。"
                        f"clip_id '{clip_id}' 可用的传感器: {list(available_sensors)}"
                    )

                extrinsics = {
                    'qx': float(row['qx']),
                    'qy': float(row['qy']),
                    'qz': float(row['qz']),
                    'qw': float(row['qw']),
                    'x': float(row['x']),
                    'y': float(row['y']),
                    'z': float(row['z']),
                }

                return extrinsics

        except Exception:
            # 继续尝试下一个chunk
            continue

    raise FileNotFoundError(f"找不到相机外参，clip_id: {clip_id}, camera: {camera_name}")
