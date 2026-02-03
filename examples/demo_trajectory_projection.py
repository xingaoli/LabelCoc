#!/usr/bin/env python3
"""
自车轨迹投影Demo - 将未来轨迹投影到前视摄像头图像上

使用方法:
    python demo_trajectory_projection.py --clip_id <clip_id> --frame_number <frame_number>

示例:
    python demo_trajectory_projection.py --clip_id abc123 --frame_number 100
"""

import argparse
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.collections import LineCollection
from pathlib import Path
import cv2

from core.video_manager import VideoManager
from utils.data_loaders import (
    load_egomotion,
    load_camera_intrinsics,
    load_camera_extrinsics,
    find_video_file,
    get_frame_timestamp
)
from utils.trajectory_projection import (
    project_future_trajectory,
    get_trajectory_colors,
    get_interpolated_trajectory
)
from utils.camera.ftheta import FThetaCamera


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='自车轨迹投影Demo')
    parser.add_argument('--clip_id', type=str, required=True, help='视频clip ID')
    parser.add_argument('--frame_number', type=int, default=100, help='起始帧号')
    parser.add_argument('--future_duration', type=float, default=5.0, help='未来轨迹时长（秒）')
    parser.add_argument('--time_interval', type=float, default=0.1, help='轨迹点时间间隔（秒）')
    parser.add_argument('--camera', type=str, default='front_wide',
                       choices=['front_wide', 'front_narrow', 'left', 'right', 'rear_left', 'rear_right'],
                       help='相机名称')
    parser.add_argument('--output', type=str, default='trajectory_projection.png', help='输出图像文件名')
    parser.add_argument('--show', action='store_true', help='显示图像窗口')

    return parser.parse_args()


def load_video_frame(video_path: str, frame_number: int) -> np.ndarray:
    """
    从视频加载指定帧

    Args:
        video_path: 视频文件路径
        frame_number: 帧号

    Returns:
        图像数组 (H, W, 3) BGR格式
    """
    import cv2

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"无法打开视频: {video_path}")

    # 跳转到指定帧
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)

    # 读取帧
    ret, frame = cap.read()
    cap.release()

    if not ret:
        raise ValueError(f"无法读取帧 {frame_number}")

    return frame


def visualize_trajectory(
    image: np.ndarray,
    pixel_coords: np.ndarray,
    valid_mask: np.ndarray,
    future_duration: float = 5.0,
    output_file: str = 'trajectory_projection.png',
    show_window: bool = False
):
    """
    可视化轨迹投影

    Args:
        image: 背景图像 (H, W, 3) BGR格式
        pixel_coords: 投影的像素坐标 (N, 2)
        valid_mask: 有效点掩码 (N,)
        future_duration: 轨迹时长（秒）
        output_file: 输出文件名
        show_window: 是否显示窗口
    """
    # 转换BGR到RGB
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # 创建图像
    fig, ax = plt.subplots(1, 1, figsize=(16, 9))
    ax.imshow(image_rgb)

    # 筛选有效点
    valid_coords = pixel_coords[valid_mask]

    if len(valid_coords) < 2:
        print(f"警告: 只有 {len(valid_coords)} 个有效投影点，无法绘制轨迹")
        ax.set_title('自车未来轨迹投影（数据不足）')
    else:
        # 生成渐变颜色
        colors = get_trajectory_colors(len(valid_coords), color_start=(0, 255, 0), color_end=(255, 0, 0))
        colors_normalized = colors.astype(float) / 255.0

        # 创建线段集合以实现渐变色
        points = valid_coords.reshape(-1, 1, 2)
        segments = np.concatenate([points[:-1], points[1:]], axis=1)

        # 创建LineCollection
        lc = LineCollection(segments, colors=colors_normalized[:-1], linewidth=3, alpha=0.8)
        ax.add_collection(lc)

        # 绘制轨迹点
        ax.scatter(valid_coords[:, 0], valid_coords[:, 1], c=colors_normalized, s=50, edgecolors='white', linewidths=1, zorder=5)

        # 标记起点和终点
        ax.plot(valid_coords[0, 0], valid_coords[0, 1], 'go', markersize=15, label='起点', markeredgecolor='white', markeredgewidth=2, zorder=10)
        ax.plot(valid_coords[-1, 0], valid_coords[-1, 1], 'r*', markersize=20, label='终点', markeredgecolor='white', markeredgewidth=1, zorder=10)

        # 添加箭头指示方向（在轨迹中点）
        mid_idx = len(valid_coords) // 2
        if mid_idx < len(valid_coords) - 1:
            dx = valid_coords[mid_idx + 1, 0] - valid_coords[mid_idx, 0]
            dy = valid_coords[mid_idx + 1, 1] - valid_coords[mid_idx, 1]
            ax.arrow(valid_coords[mid_idx, 0], valid_coords[mid_idx, 1],
                    dx * 5, dy * 5,
                    head_width=20, head_length=15, fc='yellow', ec='black', alpha=0.8, zorder=8)

        ax.legend(loc='upper right', fontsize=12)
        ax.set_title(f'自车未来轨迹投影 (未来 {future_duration} 秒)', fontsize=16, fontweight='bold')

    # 设置坐标轴
    ax.set_xlim(0, image.shape[1])
    ax.set_ylim(image.shape[0], 0)  # 图像坐标原点在左上角
    ax.set_xlabel('像素 X', fontsize=12)
    ax.set_ylabel('像素 Y', fontsize=12)

    # 添加网格（可选）
    ax.grid(False)

    # 保存图像
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"已保存轨迹投影图像到: {output_file}")

    if show_window:
        plt.show()
    else:
        plt.close()


def print_trajectory_info(pixel_coords, valid_mask, future_timestamps, future_duration):
    """打印轨迹信息"""
    print(f"\n=== 轨迹投影信息 ===")
    print(f"轨迹时长: {future_duration} 秒")
    print(f"轨迹点数量: {len(pixel_coords)}")
    print(f"有效投影点: {valid_mask.sum()}")
    print(f"无效点数: {(~valid_mask).sum()}")

    if valid_mask.sum() > 0:
        valid_coords = pixel_coords[valid_mask]
        print(f"\n有效点坐标范围:")
        print(f"  X: [{valid_coords[:, 0].min():.1f}, {valid_coords[:, 0].max():.1f}]")
        print(f"  Y: [{valid_coords[:, 1].min():.1f}, {valid_coords[:, 1].max():.1f}]")


def main():
    """主函数"""
    args = parse_args()

    print(f"=== 自车轨迹投影Demo ===")
    print(f"Clip ID: {args.clip_id}")
    print(f"相机: {args.camera}")
    print(f"帧号: {args.frame_number}")
    print(f"未来轨迹: {args.future_duration} 秒，间隔 {args.time_interval} 秒")

    try:
        # 1. 加载数据
        print("\n[1/6] 加载egomotion数据...")
        egomotion_df = load_egomotion(args.clip_id)

        # 转换为numpy数组
        egomotion_data = egomotion_df[[
            'timestamp', 'x', 'y', 'z', 'qx', 'qy', 'qz', 'qw'
        ]].values

        print(f"  加载了 {len(egomotion_data)} 条egomotion记录")
        print(f"  时间戳范围: {egomotion_data[0, 0]/1e6:.2f}s - {egomotion_data[-1, 0]/1e6:.2f}s")

        print("\n[2/6] 加载相机内参...")
        camera_intrinsics = load_camera_intrinsics(args.clip_id, args.camera)
        ftheta_camera = FThetaCamera.from_numpy(camera_intrinsics)
        print(f"  相机尺寸: {ftheta_camera.width} x {ftheta_camera.height}")
        print(f"  光学中心: ({ftheta_camera.center[0]:.1f}, {ftheta_camera.center[1]:.1f})")

        print("\n[3/6] 加载相机外参...")
        camera_extrinsics = load_camera_extrinsics(args.clip_id, args.camera)
        print(f"  cam2ego: x={camera_extrinsics['x']:.3f}, y={camera_extrinsics['y']:.3f}, z={camera_extrinsics['z']:.3f}")

        print("\n[4/6] 加载视频帧...")
        video_path = find_video_file(args.clip_id, args.camera)
        if video_path is None:
            raise FileNotFoundError(f"找不到视频文件: {args.clip_id}, {args.camera}")

        frame = load_video_frame(str(video_path), args.frame_number)

        # 获取FPS
        import cv2
        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        cap.release()

        print(f"  视频FPS: {fps:.2f}")
        print(f"  图像尺寸: {frame.shape[1]} x {frame.shape[0]}")

        # 计算t0时刻时间戳
        t0_timestamp = get_frame_timestamp(args.frame_number, fps)
        print(f"  t0时刻: {t0_timestamp / 1e6:.3f} 秒")

        print("\n[5/6] 执行轨迹投影...")
        pixel_coords, valid_mask, future_timestamps = project_future_trajectory(
            egomotion_data=egomotion_data,
            t0_timestamp=t0_timestamp,
            future_duration=args.future_duration,
            time_interval=args.time_interval,
            camera_intrinsics=camera_intrinsics,
            camera_extrinsics=camera_extrinsics,
            ftheta_camera=ftheta_camera
        )

        # 打印轨迹信息
        print_trajectory_info(pixel_coords, valid_mask, future_timestamps, args.future_duration)

        print("\n[6/6] 生成可视化...")
        visualize_trajectory(
            image=frame,
            pixel_coords=pixel_coords,
            valid_mask=valid_mask,
            future_duration=args.future_duration,
            output_file=args.output,
            show_window=args.show
        )

        print("\n=== 完成 ===")

    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
