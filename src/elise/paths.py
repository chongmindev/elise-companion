"""Filesystem locations for content and the download cache."""

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    return Path(os.environ.get("ELISE_DATA_DIR") or REPO_ROOT / "data")


def cache_dir() -> Path:
    return Path(os.environ.get("ELISE_CACHE_DIR") or REPO_ROOT / ".cache")
