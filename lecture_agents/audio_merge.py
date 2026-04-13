"""Concatenate audio chunks with ffmpeg (MP3/WAV) into one file per slide."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from lecture_agents.ffmpeg_util import ffmpeg_executable


def ffmpeg_bin() -> str:
    return ffmpeg_executable()


def _run(cmd: list[str]) -> None:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(
            f"ffmpeg failed: {' '.join(cmd)}\n{p.stderr or p.stdout}"
        )


def concat_audio_files(parts: list[Path], out_path: Path) -> None:
    """
    Join same-format segments (e.g. all MP3 from edge-tts, or all WAV from Gemini TTS).
    Uses stream copy when possible.
    """
    if not parts:
        raise ValueError("No audio parts to concatenate.")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if len(parts) == 1:
        # Copy single file to destination
        out_path.write_bytes(parts[0].read_bytes())
        return

    ffmpeg = ffmpeg_bin()
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".txt",
        delete=False,
        encoding="utf-8",
    ) as tf:
        list_path = Path(tf.name)
        for p in parts:
            safe = p.resolve().as_posix().replace("'", "'\\''")
            tf.write(f"file '{safe}'\n")

    try:
        _run(
            [
                ffmpeg,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                list_path.as_posix(),
                "-c",
                "copy",
                out_path.as_posix(),
            ]
        )
    finally:
        list_path.unlink(missing_ok=True)


def wav_to_mp3(wav_path: Path, mp3_path: Path) -> None:
    """Re-encode WAV to MP3 (libmp3lame)."""
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    _run(
        [
            ffmpeg_bin(),
            "-y",
            "-i",
            wav_path.as_posix(),
            "-codec:a",
            "libmp3lame",
            "-qscale:a",
            "4",
            mp3_path.as_posix(),
        ]
    )
