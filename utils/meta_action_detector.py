"""
Meta-action detector for real-time action classification.

Extracted from datasets_official_code/physical_ai_av_datasets_src/3_meta_action_annotation.py
Provides simplified detection logic without smoothing (for single-frame real-time use).
"""

from dataclasses import dataclass
from typing import Tuple


@dataclass
class MetaActionConfig:
    """Configuration thresholds for meta-action detection."""

    # Longitudinal thresholds (m/s²)
    strong_accel_threshold: float = 2.0
    gentle_accel_threshold: float = 0.5
    gentle_decel_threshold: float = -0.5
    strong_decel_threshold: float = -2.0
    stop_speed_threshold: float = 0.5  # m/s

    # Lateral thresholds (curvature-based, 1/m)
    sharp_steer_threshold: float = 0.01
    gentle_steer_threshold: float = 0.002


# Default configuration
DEFAULT_CONFIG = MetaActionConfig()


def detect_longitudinal_action(
    vx: float,
    speed: float,
    acceleration: float,
    config: MetaActionConfig = None
) -> str:
    """
    Detect longitudinal meta-action from single frame data.

    Args:
        vx: Forward velocity (m/s), negative indicates reverse
        speed: Speed magnitude (m/s)
        acceleration: Longitudinal acceleration (m/s²)
        config: Detection configuration (uses default if None)

    Returns:
        Longitudinal action label
    """
    if config is None:
        config = DEFAULT_CONFIG

    # Check for reverse (negative velocity in x-direction indicates backing up)
    if vx < -0.5:
        return 'Reverse'

    # Check for stop
    if speed < config.stop_speed_threshold:
        return 'Stop'

    # Check acceleration states
    if acceleration > config.strong_accel_threshold:
        return 'Strong accelerate'

    if acceleration > config.gentle_accel_threshold:
        return 'Gentle accelerate'

    if acceleration < config.strong_decel_threshold:
        return 'Strong decelerate'

    if acceleration < config.gentle_decel_threshold:
        return 'Gentle decelerate'

    # Default: maintain speed
    return 'Maintain speed'


def detect_lateral_action(
    vx: float,
    curvature: float,
    config: MetaActionConfig = None
) -> str:
    """
    Detect lateral meta-action from single frame data.

    Args:
        vx: Forward velocity (m/s), negative indicates reverse
        curvature: Path curvature (1/m)
        config: Detection configuration (uses default if None)

    Returns:
        Lateral action label
    """
    if config is None:
        config = DEFAULT_CONFIG

    # Check if reversing
    if vx < -0.5:
        # During reverse, check steering direction
        if curvature < -config.gentle_steer_threshold:
            return 'Reverse left'
        if curvature > config.gentle_steer_threshold:
            return 'Reverse right'
        return 'Reverse'

    # Normal forward driving
    if curvature < -config.sharp_steer_threshold:
        return 'Sharp steer left'

    if curvature > config.sharp_steer_threshold:
        return 'Sharp steer right'

    if curvature < -config.gentle_steer_threshold:
        return 'Steer left'

    if curvature > config.gentle_steer_threshold:
        return 'Steer right'

    # Default: go straight
    return 'Go straight'


def detect_meta_actions(
    vx: float,
    vy: float,
    ax: float,
    curvature: float,
    config: MetaActionConfig = None
) -> Tuple[str, str]:
    """
    Detect both longitudinal and lateral meta-actions from single frame data.

    Args:
        vx: Forward velocity (m/s)
        vy: Lateral velocity (m/s)
        ax: Longitudinal acceleration (m/s²)
        curvature: Path curvature (1/m)
        config: Detection configuration (uses default if None)

    Returns:
        Tuple of (longitudinal_action, lateral_action)
    """
    import math

    # Calculate speed magnitude
    speed = math.sqrt(vx**2 + vy**2)

    long_action = detect_longitudinal_action(vx, speed, ax, config)
    lat_action = detect_lateral_action(vx, curvature, config)

    return long_action, lat_action
