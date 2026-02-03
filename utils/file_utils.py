"""File utility functions."""

from pathlib import Path


def ensure_directory(path: str | Path) -> Path:
    """Ensure directory exists, create if not.

    Args:
        path: Directory path

    Returns:
        Path object
    """
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_relative_path(full_path: str, base_path: str) -> str:
    """Get relative path from base path.

    Args:
        full_path: Full path
        base_path: Base path

    Returns:
        Relative path
    """
    return str(Path(full_path).relative_to(Path(base_path)))
