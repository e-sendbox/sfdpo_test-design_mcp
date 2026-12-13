from __future__ import annotations

from pathlib import Path


SERVER_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = SERVER_ROOT / "data"


def data_dir() -> Path:
    if not DATA_DIR.is_dir():
        raise FileNotFoundError(f"data directory missing: {DATA_DIR}")
    return DATA_DIR


def safe_path(root: Path, *parts: str) -> Path:
    root = root.resolve()
    path = root.joinpath(*parts).resolve()
    if path != root and root not in path.parents:
        raise ValueError(f"path escapes data directory: {path}")
    return path


def require_files(root: Path, names: list[str]) -> list[str]:
    return [name for name in names if not safe_path(root, name).is_file()]
