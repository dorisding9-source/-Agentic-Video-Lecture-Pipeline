"""Resolve the repository root (directory containing `lecture_video/`)."""

from __future__ import annotations

import os
from pathlib import Path


def repo_root() -> Path:
    env = os.environ.get("LECTURE_VIDEO_ROOT")
    if env:
        return Path(env).resolve()
    return Path(__file__).resolve().parent.parent
