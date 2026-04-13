"""Resolve ffmpeg binary: PATH, FFMPEG_PATH, or common Homebrew locations."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

# Load repo `.env` so FFMPEG_PATH can be set there (same as other tools).
try:
    import lecture_agents.config  # noqa: F401
except ImportError:
    pass


def _usable_ffmpeg(path: Path) -> bool:
    """True if path looks like an ffmpeg binary we can invoke."""
    if not path.exists() or path.is_dir():
        return False
    # X_OK can spuriously fail on some macOS setups; still accept a normal file/symlink.
    return os.access(path, os.X_OK) or path.is_file()


def _path_for_which() -> str:
    """Prepend typical Homebrew dirs so ``which`` works when IDE omits them from PATH."""
    extra = "/opt/homebrew/bin:/usr/local/bin:/opt/homebrew/sbin:/usr/local/sbin"
    return f"{extra}:{os.environ.get('PATH', '')}"


def ffmpeg_executable() -> str:
    """
    Find ffmpeg. Cursor/IDE launches often inherit a minimal PATH (no Homebrew),
    so we search common locations explicitly and optionally ask Homebrew for its prefix.

    Set ``FFMPEG_PATH`` to the full path if needed.
    """
    override = os.environ.get("FFMPEG_PATH", "").strip()
    if override and _usable_ffmpeg(Path(override)):
        return override

    # Prefer shutil.which with an augmented PATH (path= added in Python 3.12)
    try:
        found = shutil.which("ffmpeg", path=_path_for_which())
    except TypeError:
        old = os.environ.get("PATH", "")
        os.environ["PATH"] = _path_for_which()
        try:
            found = shutil.which("ffmpeg")
        finally:
            os.environ["PATH"] = old
    if found:
        return found

    for candidate in (
        "/opt/homebrew/bin/ffmpeg",
        "/usr/local/bin/ffmpeg",
    ):
        p = Path(candidate)
        if _usable_ffmpeg(p):
            return str(p)

    brew_bin = shutil.which("brew", path=_path_for_which())
    if brew_bin:
        try:
            proc = subprocess.run(
                [brew_bin, "--prefix"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if proc.returncode == 0:
                prefix = proc.stdout.strip()
                brew_ffmpeg = Path(prefix) / "bin" / "ffmpeg"
                if _usable_ffmpeg(brew_ffmpeg):
                    return str(brew_ffmpeg)
        except (FileNotFoundError, subprocess.SubprocessError, OSError):
            pass

    raise RuntimeError(
        "ffmpeg not found. Install it (e.g. brew install ffmpeg) or set "
        "FFMPEG_PATH to the full path to the ffmpeg binary."
    )
