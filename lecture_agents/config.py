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
        if key:
            os.environ[key] = val


try:
    from dotenv import load_dotenv

    # Allow .env to win over empty placeholder vars some hosts inject in the environment.
    load_dotenv(_REPO_ROOT / ".env", override=True)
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
    # Older IDs like gemini-2.0-flash may 404 for new API keys; override via GEMINI_MODEL.
    return os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()


def gemini_tts_model() -> str:
    """Gemini preview TTS model (see ai.google.dev Gemini speech generation)."""
    return os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts").strip()


def gemini_tts_voice() -> str:
    return os.environ.get("GEMINI_TTS_VOICE", "Kore").strip()


def elevenlabs_api_key() -> str | None:
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    return k or None


def elevenlabs_voice_id() -> str:
    return os.environ.get("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM").strip()
