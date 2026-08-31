import os
import shutil
from pathlib import Path
from typing import Optional


def ensure_dir(dir_path: str | Path) -> Path:
    """Ensures a directory exists and returns Path object."""
    path = Path(dir_path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def safe_delete_file(file_path: Optional[str | Path]):
    """Safely deletes a file if it exists."""
    if file_path:
        try:
            path = Path(file_path)
            if path.exists() and path.is_file():
                path.unlink()
        except Exception as e:
            print(f"Warning: Failed to delete file {file_path}: {e}")


def get_file_size_mb(file_path: str | Path) -> float:
    """Returns file size in megabytes."""
    path = Path(file_path)
    if path.exists():
        return round(path.stat().st_size / (1024 * 1024), 2)
    return 0.0
