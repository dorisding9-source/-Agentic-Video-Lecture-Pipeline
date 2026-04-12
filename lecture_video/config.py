import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_env_file() -> None:
    path = _REPO_ROOT / ".env"
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


try:
    from dotenv import load_dotenv

    load_dotenv(_REPO_ROOT / ".env")
except ImportError:
    _load_env_file()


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
