"""
相机基类 - 简化版
Copyright (c) 2025 NVIDIA CORPORATION & AFFILIATES
SPDX-License-Identifier: MIT
"""

from typing import Union
from abc import ABC, abstractmethod
import torch
import numpy as np


class CameraBase(ABC):
    """相机基类，定义了相机的抽象接口"""

    def __init__(self):
        pass

    @abstractmethod
    def ray2pixel_torch(self, rays: torch.Tensor) -> torch.Tensor:
        """将光线（相机坐标系）投影到像素坐标"""
        raise NotImplementedError

    @abstractmethod
    def ray2pixel_np(self, rays: np.ndarray) -> np.ndarray:
        """将光线（相机坐标系）投影到像素坐标 (numpy版本)"""
        raise NotImplementedError

    @abstractmethod
    def pixel2ray_torch(self, pixels: torch.Tensor) -> torch.Tensor:
        """将像素坐标反投影到光线（相机坐标系）"""
        raise NotImplementedError

    @abstractmethod
    def pixel2ray_np(self, pixels: np.ndarray) -> np.ndarray:
        """将像素坐标反投影到光线（相机坐标系）(numpy版本)"""
        raise NotImplementedError

    def ray2pixel(self, rays: Union[torch.Tensor, np.ndarray]) -> Union[torch.Tensor, np.ndarray]:
        """
        将光线投影到像素坐标（自动选择torch或numpy版本）

        Args:
            rays: (M, 3), 光线向量，在相机坐标系中（opencv约定）

        Returns:
            pixel_coords: (M, 2), 像素坐标

        坐标系约定:
             z (前)
            /
           o ------> x (右)
           |
           v y (下)
        """
        if isinstance(rays, torch.Tensor):
            return self.ray2pixel_torch(rays)
        else:
            return self.ray2pixel_np(rays)

    def pixel2ray(self, pixels: Union[torch.Tensor, np.ndarray]) -> Union[torch.Tensor, np.ndarray]:
        """
        将像素坐标反投影为光线（自动选择torch或numpy版本）

        Args:
            pixels: (M, 2), 像素坐标，未归一化

        Returns:
            rays: (M, 3), 光线向量，在相机坐标系中（opencv约定）

        坐标系约定:
             z (前)
            /
           o ------> x (右)
           |
           v y (下)
        """
        if isinstance(pixels, torch.Tensor):
            return self.pixel2ray_torch(pixels)
        else:
            return self.pixel2ray_np(pixels)

    @staticmethod
    def transform_points_torch(points: torch.Tensor, tfm: torch.Tensor) -> torch.Tensor:
        """
        使用4x4变换矩阵变换点（torch版本）

        Args:
            points: (M, 3), 输入点
            tfm: (4, 4), 变换矩阵

        Returns:
            points_transformed: (M, 3), 变换后的点
        """
        transformed_points = tfm[:3, :3] @ points.T + tfm[:3, 3].unsqueeze(-1)
        return transformed_points.T

    @staticmethod
    def transform_points_np(points: np.ndarray, tfm: np.ndarray) -> np.ndarray:
        """
        使用4x4变换矩阵变换点（numpy版本）

        Args:
            points: (M, 3), 输入点
            tfm: (4, 4), 变换矩阵

        Returns:
            points_transformed: (M, 3), 变换后的点
        """
        transformed_points = tfm[:3, :3] @ points.T + tfm[:3, 3].reshape(-1, 1)
        return transformed_points.T

    @staticmethod
    def transform_points(points: Union[torch.Tensor, np.ndarray],
                        tfm: Union[torch.Tensor, np.ndarray]) -> Union[torch.Tensor, np.ndarray]:
        """
        使用4x4变换矩阵变换点（自动选择torch或numpy版本）

        Args:
            points: (M, 3), 输入点
            tfm: (4, 4), 变换矩阵

        Returns:
            points_transformed: (M, 3), 变换后的点
        """
        assert isinstance(points, type(tfm)), \
            f"points和tfm必须是相同类型，但得到 {type(points)} 和 {type(tfm)}"

        if isinstance(points, torch.Tensor):
            return CameraBase.transform_points_torch(points, tfm)
        else:
            return CameraBase.transform_points_np(points, tfm)
