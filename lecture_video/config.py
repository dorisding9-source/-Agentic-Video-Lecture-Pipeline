import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def gemini_api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "Set GEMINI_API_KEY in .env or the environment for Gemini agent steps."
        )
    return key


def default_work_dir() -> Path:
    return Path(os.environ.get("LECTURE_VIDEO_WORK", "work")).resolve()


def gemini_model() -> str:
    return os.environ.get("GEMINI_MODEL", "gemini-2.0-flash").strip()
