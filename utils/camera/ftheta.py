"""
FTheta相机模型 - 精简版
Copyright (c) 2025 NVIDIA CORPORATION & AFFILIATES
SPDX-License-Identifier: MIT

FTheta相机模型用于鱼眼/广角镜头的畸变校正和投影
"""

import math
from typing import Tuple
import numpy as np
import torch
from numpy.polynomial.polynomial import Polynomial
from scipy.optimize import curve_fit

from utils.camera.base import CameraBase


def compute_max_distance_to_border(image_size_component: float, principal_point_component: float) -> float:
    """
    计算从主点到图像边界的最大距离

    Args:
        image_size_component: 图像尺寸分量（宽度或高度）
        principal_point_component: 主点坐标分量（cx或cy）

    Returns:
        从主点到边界的最大距离
    """
    center = 0.5 * image_size_component
    if principal_point_component > center:
        return principal_point_component
    else:
        return image_size_component - principal_point_component


def compute_max_radius(image_size: np.ndarray, principal_point: np.ndarray) -> float:
    """
    计算从主点到图像边界的最大半径
    """
    max_diag = np.array([
        compute_max_distance_to_border(image_size[0], principal_point[0]),
        compute_max_distance_to_border(image_size[1], principal_point[1]),
    ])
    return np.linalg.norm(max_diag).item()


def compute_ftheta_fw_mapping_max_angle(fwpoly: np.ndarray, max_radius_pixels: float) -> float:
    """
    计算前向映射的有效最大角度

    Args:
        fwpoly: 前向多项式系数
        max_radius_pixels: 最大像素半径

    Returns:
        最大角度（弧度）
    """
    MAX_ANGLE = np.pi
    DOMAIN_SAMPLE_COUNT = 2000
    STEP_SIZE = MAX_ANGLE / DOMAIN_SAMPLE_COUNT

    angle = 0.0
    for i in range(1, DOMAIN_SAMPLE_COUNT + 1):
        next_angle = i * STEP_SIZE
        next_r = eval_polynomial(
            np.asarray(next_angle).reshape(1), fwpoly
        ).item()

        # 计算导数
        d_next_r = eval_polynomial_derivative(np.asarray(next_angle).reshape(1), fwpoly).item()

        if d_next_r <= 0.0:
            break

        angle = next_angle
        if next_r > max_radius_pixels:
            break

    return angle


def eval_polynomial(xs: np.ndarray, coeffs: np.ndarray) -> np.ndarray:
    """
    使用Horner格式计算多项式值

    Args:
        xs: 输入值 [N,]
        coeffs: 多项式系数 [D,]

    Returns:
        多项式值
    """
    ret = np.zeros(len(xs), dtype=xs.dtype)

    for coeff in reversed(coeffs):
        ret = ret * xs + coeff

    return ret


def eval_polynomial_derivative(xs: np.ndarray, coeffs: np.ndarray) -> np.ndarray:
    """
    使用Horner格式计算多项式导数

    Args:
        xs: 输入值 [N,]
        coeffs: 多项式系数 [D,]

    Returns:
        多项式导数值
    """
    ret = np.zeros(len(xs), dtype=xs.dtype)

    for i, coeff in enumerate(reversed(coeffs[:-1])):
        ret = ret * xs + coeff * (len(coeffs) - 1 - i)

    return ret


def approximate_polynomial_inverse(coeffs: np.ndarray, range_min: float, range_max: float) -> np.ndarray:
    """
    计算多项式的近似逆多项式，固定第一个系数为零

    Args:
        coeffs: 原多项式系数
        range_min: 采样范围最小值
        range_max: 采样范围最大值

    Returns:
        逆多项式系数
    """
    def f4(x, b, x1, x2, x3, x4):
        """4次多项式"""
        return b + x * (x1 + x * (x2 + x * (x3 + x * x4)))

    def f5(x, b, x1, x2, x3, x4, x5):
        """5次多项式"""
        return b + x * (x1 + x * (x2 + x * (x3 + x * (x4 + x * x5))))

    SAMPLE_COUNT = 500
    samples_y = np.linspace(range_min, range_max, SAMPLE_COUNT)
    samples_x = eval_polynomial(samples_y, coeffs.astype(np.float64))

    if (poly_degree := len(coeffs) - 1) == 4:
        bounds = (
            [0, -np.inf, -np.inf, -np.inf, -np.inf],
            [np.finfo(np.float64).eps, np.inf, np.inf, np.inf, np.inf],
        )
        inv_coeffs, _ = curve_fit(f4, samples_x, samples_y, bounds=bounds)
    elif poly_degree == 5:
        bounds = (
            [0, -np.inf, -np.inf, -np.inf, -np.inf, -np.inf],
            [np.finfo(np.float64).eps, np.inf, np.inf, np.inf, np.inf, np.inf],
        )
        inv_coeffs, _ = curve_fit(f5, samples_x, samples_y, bounds=bounds)
    else:
        raise ValueError(f"不支持的多项式次数 {poly_degree}")

    return np.array([np.float32(val) if i > 0 else 0 for i, val in enumerate(inv_coeffs)], dtype=np.float32)


class FThetaCamera(CameraBase):
    """
    FTheta相机模型 - 用于鱼眼/广角镜头

    使用多项式模型描述镜头畸变
    """

    def __init__(
        self,
        cx: float,
        cy: float,
        width: int,
        height: int,
        poly: np.ndarray = None,
        is_bw_poly: bool = True,
        linear_cde: np.ndarray = np.array([1, 0, 0], dtype=np.float32),
        dtype=torch.float32,
        device=None
    ):
        """
        初始化FTheta相机

        Args:
            cx: 光学中心x坐标
            cy: 光学中心y坐标
            width: 图像宽度
            height: 图像高度
            poly: FTheta模型的多项式系数（通常是5个系数）
            is_bw_poly: poly是否为反向多项式（像素→角度）
            linear_cde: 线性约束矩阵 [c, d, e]，矩阵 A = [[c, d], [e, 1]]
            device: 计算设备
        """
        assert len(poly) == 6, f"poly必须有6个系数，得到 {len(poly)}"
        assert len(linear_cde) == 3, f"linear_cde必须有3个系数，得到 {len(linear_cde)}"

        self._center = np.asarray([cx, cy], dtype=np.float32)
        self._width = int(width)
        self._height = int(height)
        self.device = device if device is not None else torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.dtype = dtype
        self.reference_poly = 'bw' if is_bw_poly else 'fw'

        # 线性约束矩阵
        self.linear_cde = linear_cde
        c, d, e = linear_cde.tolist()

        self.A = np.array([[c, d], [e, 1]], dtype=np.float32)
        self.inv_A = np.array([[1, -d], [-e, c]], dtype=np.float32) / (c - e * d)

        if is_bw_poly:
            self._bw_poly = Polynomial(poly)
            self._fw_poly = self._compute_fw_poly()
        else:
            self._fw_poly = Polynomial(poly)
            self._bw_poly = self._compute_bw_poly()

        self._horizontal_fov = None
        self._vertical_fov = None
        self._max_angle = None
        self._max_ray_angle = None

        self._intrinsics = np.array([cx, cy, width, height, *poly, 1 if is_bw_poly else 0, *linear_cde], dtype=np.float32)

        self._update_calibrated_camera()
        self._cache_torch_tensors()

    def _cache_torch_tensors(self):
        """缓存torch张量"""
        self._max_ray_angle_torch = torch.tensor(self._max_ray_angle, dtype=self.dtype, device=self.device)
        self._fw_poly_torch = torch.tensor(self._fw_poly.coef, dtype=self.dtype, device=self.device)
        self._fw_poly_powers_torch = torch.arange(len(self._fw_poly_torch), dtype=self.dtype, device=self.device)
        self._max_ray_distortion_torch = torch.tensor(self._max_ray_distortion, dtype=self.dtype, device=self.device)
        self._center_torch = torch.tensor(self._center, dtype=self.dtype, device=self.device)
        self._A_torch = torch.tensor(self.A, dtype=self.dtype, device=self.device)
        self._inv_A_torch = torch.tensor(self.inv_A, dtype=self.dtype, device=self.device)

    @property
    def width(self) -> int:
        """返回图像宽度"""
        return self._width

    @property
    def height(self) -> int:
        """返回图像高度"""
        return self._height

    @property
    def center(self) -> np.ndarray:
        """返回光学中心"""
        return self._center

    @property
    def intrinsics(self) -> np.ndarray:
        """
        返回内参数组

        Returns:
            [cx, cy, width, height, poly(6), is_bw_poly, linear_c, linear_d, linear_e]
        """
        return self._intrinsics

    def _update_calibrated_camera(self):
        """更新相机校准参数"""
        self._compute_fov()
        self._max_ray_angle = (self._max_angle).copy()

        # 计算最大畸变参数
        val = self._fw_poly(self._max_ray_angle).item()
        dval = self._fw_poly.deriv()(self._max_ray_angle).item()

        if dval < 0:
            raise ArithmeticError("FThetaCamera: 在图像边缘的畸变导数为负")

        self._max_ray_distortion = np.asarray([val, dval], dtype=np.float32)

    def _compute_fw_poly(self):
        """
        计算前向多项式（角度→像素距离）

        通过对反向多项式求逆得到
        """
        max_value = compute_max_radius([self._width, self._height], self._center)
        coeffs = approximate_polynomial_inverse(self._bw_poly.coef, 0, max_value)

        return Polynomial(
            [np.float32(val) if i > 0 else 0 for i, val in enumerate(coeffs)]
        )

    def _compute_bw_poly(self):
        """计算反向多项式（像素距离→角度）"""
        max_pixel_radius = compute_max_radius([self._width, self._height], self._center)
        max_value = compute_ftheta_fw_mapping_max_angle(self._fw_poly.coef, max_pixel_radius)
        coeffs = approximate_polynomial_inverse(self._fw_poly.coef, 0, max_value)
        return Polynomial(
            [np.float32(val) if i > 0 else 0 for i, val in enumerate(coeffs)]
        )

    def _compute_fov(self):
        """计算视场角"""
        max_x = self._width - 1
        max_y = self._height - 1

        point_left = np.asarray([0, self._center[1]], dtype=np.float32)
        point_right = np.asarray([max_x, self._center[1]], dtype=np.float32)
        point_top = np.asarray([self._center[0], 0], dtype=np.float32)
        point_bottom = np.asarray([self._center[0], max_y], dtype=np.float32)

        fov_left = self._get_pixel_fov(point_left)
        fov_right = self._get_pixel_fov(point_right)
        fov_top = self._get_pixel_fov(point_top)
        fov_bottom = self._get_pixel_fov(point_bottom)

        self._vertical_fov = fov_top + fov_bottom
        self._horizontal_fov = fov_left + fov_right
        self._compute_max_angle()

    def _compute_max_angle(self):
        """计算最大光线角度"""
        max_x = self._width - 1
        max_y = self._height - 1

        p = np.asarray(
            [[0, 0], [max_x, 0], [0, max_y], [max_x, max_y]], dtype=np.float32
        )

        self._max_angle = max(
            max(self._get_pixel_fov(p[0, ...]), self._get_pixel_fov(p[1, ...])),
            max(self._get_pixel_fov(p[2, ...]), self._get_pixel_fov(p[3, ...])),
        )

    def _get_pixel_fov(self, pt: np.ndarray) -> float:
        """获取给定像素的视场角"""
        ray, _ = self.pixel2ray_np(pt)
        fov = np.arctan2(np.linalg.norm(ray[:, :2], axis=1), ray[:, 2])
        return fov

    def pixel2ray_np(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        反投影：2D像素 → 3D光线

        Args:
            x: 像素坐标 (n_points, 2)，第一列是x，第二列是y

        Returns:
            rays: 反投影的3D光线 (n_points, 3)
            valid: 布尔标志，表示每个像素是否有效
        """
        if np.ndim(x) == 1:
            x = x[np.newaxis, :]

        x = x.astype(np.float32)
        xd = np.einsum('ij,nj -> ni', self.inv_A, x - self._center)
        xd_norm = np.linalg.norm(xd, axis=1, keepdims=True)
        alpha = self._bw_poly(xd_norm)
        sin_alpha = np.sin(alpha)

        rx = sin_alpha * xd[:, 0:1] / xd_norm
        ry = sin_alpha * xd[:, 1:] / xd_norm
        rz = np.cos(alpha)

        rays = np.hstack((rx, ry, rz))
        valid = (xd_norm > np.finfo(np.float32).eps).squeeze()
        rays[~valid, :] = (0, 0, 1)

        return rays, valid

    def pixel2ray_torch(self, pixels: torch.Tensor) -> torch.Tensor:
        """
        反投影：2D像素 → 3D光线 (torch版本)

        Args:
            pixels: 像素坐标 (M, 2)

        Returns:
            rays: 光线方向向量 (M, 3)
            valid: 布尔标志 (M,)
        """
        if pixels.dim() == 1:
            pixels = pixels.unsqueeze(0)

        xd = torch.einsum('ij,nj -> ni', self._inv_A_torch, pixels - self._center_torch)
        xd_norm = torch.norm(xd, dim=1, keepdim=False)

        alpha = torch.zeros_like(xd_norm)
        for i, coef in enumerate(self._bw_poly.coef):
            alpha += coef * torch.pow(xd_norm, i)

        sin_alpha = torch.sin(alpha)

        valid = (xd_norm > torch.finfo(self.dtype).eps).squeeze()
        rays = torch.empty(pixels.shape[0], 3, dtype=self.dtype, device=pixels.device)

        rays[valid, 0] = sin_alpha[valid] * xd[valid, 0] / xd_norm[valid]
        rays[valid, 1] = sin_alpha[valid] * xd[valid, 1] / xd_norm[valid]
        rays[valid, 2] = torch.cos(alpha[valid])

        rays[~valid, 0] = 0
        rays[~valid, 1] = 0
        rays[~valid, 2] = 1

        return rays, valid

    def ray2pixel_np(self, rays: np.ndarray) -> np.ndarray:
        """
        投影：3D光线 → 2D像素

        Args:
            rays: 光线向量 (M, 3)

        Returns:
            result: 投影的像素坐标 (M, 2)
        """
        if np.ndim(rays) == 1:
            rays = rays[np.newaxis, :]

        rays = rays.astype(np.float32)

        xy_norm = np.linalg.norm(rays[:, :2], axis=1, keepdims=True)
        cos_alpha = rays[:, 2:] / np.linalg.norm(rays, axis=1, keepdims=True)

        alpha = np.empty_like(cos_alpha)
        cos_alpha_condition = np.logical_and(
            cos_alpha > -1, cos_alpha < 1
        ).squeeze()
        alpha[cos_alpha_condition] = np.arccos(cos_alpha[cos_alpha_condition])
        alpha[~cos_alpha_condition] = xy_norm[~cos_alpha_condition]

        delta = np.empty_like(cos_alpha)
        alpha_cond = alpha <= self._max_ray_angle
        delta[alpha_cond] = self._fw_poly(alpha[alpha_cond])

        # 超出范围的部分线性外推
        delta[~alpha_cond] = (
            self._max_ray_distortion[0]
            + (alpha[~alpha_cond] - self._max_ray_angle) * self._max_ray_distortion[1]
        )

        # 避免除零
        bad_norm = xy_norm <= 0
        xy_norm[bad_norm] = 1
        delta[bad_norm] = 0

        # 计算相对于中心的像素坐标
        scale = delta / xy_norm
        pixel = scale * rays

        edge_case_cond = (xy_norm <= 0).squeeze()
        pixel[edge_case_cond, :] = rays[edge_case_cond, :]
        result = np.einsum('ij,nj -> ni', self.A, pixel[:, :2]) + self._center

        return result

    def ray2pixel_torch(self, rays: torch.Tensor) -> torch.Tensor:
        """
        投影：3D光线 → 2D像素 (torch版本)

        Args:
            rays: 光线方向向量 (M, 3)

        Returns:
            result: 投影的像素坐标 (M, 2)
        """
        if rays.dim() == 1:
            rays = rays.unsqueeze(0)

        rays = rays.to(dtype=self.dtype, device=self.device)

        xy_norm = torch.norm(rays[:, :2], dim=1, keepdim=True)
        cos_alpha = rays[:, 2:] / torch.norm(rays, dim=1, keepdim=True)

        alpha = torch.empty_like(cos_alpha)
        cos_alpha_condition = torch.logical_and(
            cos_alpha > -1,
            cos_alpha < 1
        ).squeeze()
        alpha[cos_alpha_condition] = torch.acos(cos_alpha[cos_alpha_condition])
        alpha[~cos_alpha_condition] = xy_norm[~cos_alpha_condition]

        delta = torch.empty_like(cos_alpha)
        alpha_cond = alpha <= self._max_ray_angle_torch

        # 多项式计算
        alpha_powers = alpha[alpha_cond].unsqueeze(-1) ** self._fw_poly_powers_torch
        delta[alpha_cond] = torch.sum(self._fw_poly_torch * alpha_powers, dim=-1, keepdim=False)

        # 超出范围的部分线性外推
        delta[~alpha_cond] = (
            self._max_ray_distortion_torch[0]
            + (alpha[~alpha_cond] - self._max_ray_angle_torch) * self._max_ray_distortion_torch[1]
        )

        # 避免除零
        bad_norm = xy_norm <= 0
        xy_norm[bad_norm] = 1
        delta[bad_norm] = 0

        # 计算相对于中心的像素坐标
        scale = delta / xy_norm
        pixel = scale * rays

        edge_case_cond = (xy_norm <= 0).squeeze()
        pixel[edge_case_cond, :] = rays[edge_case_cond, :]

        result = torch.einsum('ij,nj -> ni', self._A_torch, pixel[:, :2]) + self._center_torch

        return result

    @classmethod
    def from_numpy(cls, intrinsics: np.ndarray, device=None):
        """
        从numpy数组创建FTheta相机

        Args:
            intrinsics: 内参数组 [cx, cy, width, height, *poly(6), is_bw_poly, *linear_cde(3)]
            device: 计算设备

        Returns:
            FThetaCamera实例
        """
        return cls(
            cx=intrinsics[0],
            cy=intrinsics[1],
            width=int(intrinsics[2]),
            height=int(intrinsics[3]),
            poly=intrinsics[4:10],
            is_bw_poly=intrinsics[10] > 0,
            linear_cde=np.array([1, 0, 0], dtype=np.float32) if len(intrinsics) < 14 else intrinsics[11:14],
            device=device
        )

    def is_ray_inside_fov(self, ray: np.ndarray) -> bool:
        """
        判断光线是否在视场内

        Args:
            ray: 3D光线

        Returns:
            是否在视场内
        """
        if np.ndim(ray) == 1:
            ray = ray[np.newaxis, :]

        ray_angle = np.arctan2(np.linalg.norm(ray[:, :2], axis=1), ray[:, 2])
        return ray_angle <= self._max_angle
