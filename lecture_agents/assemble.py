"""Assemble still images + per-slide audio into one MP4 with ffmpeg."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from lecture_agents.ffmpeg_util import ffmpeg_executable


def _run(cmd: list[str]) -> None:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(
            f"ffmpeg failed: {' '.join(cmd)}\n{p.stderr or p.stdout}"
        )


def _which_ffmpeg() -> str:
    return ffmpeg_executable()


def segments_to_mp4(
    image_paths: list[Path],
    audio_paths: list[Path],
    segments_dir: Path,
    ffmpeg_bin: str | None = None,
) -> list[Path]:
    """
    For each slide, produce a short MP4 (still image + matching audio).

    Uses ``-shortest`` so duration follows the audio stream (still image loops until audio ends),
    avoiding extra black/silent tail after the voice ends.
    """
    if len(image_paths) != len(audio_paths):
        raise ValueError("images and audio counts must match")
    ffmpeg = ffmpeg_bin or _which_ffmpeg()
    segments_dir.mkdir(parents=True, exist_ok=True)
    segment_files: list[Path] = []
    vf = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    for i, (img, aud) in enumerate(zip(image_paths, audio_paths), start=1):
        seg = segments_dir / f"segment_{i:04d}.mp4"
        cmd = [
            ffmpeg,
            "-y",
            "-loop",
            "1",
            "-i",
            img.as_posix(),
            "-i",
            aud.as_posix(),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-tune",
            "stillimage",
            "-c:a",
            "aac",
            "-pix_fmt",
            "yuv420p",
            "-shortest",
            seg.as_posix(),
        ]
        _run(cmd)
        segment_files.append(seg)
    return segment_files


def concat_segments(segment_paths: list[Path], output_mp4: Path) -> None:
    """Concatenate segment MP4s in order (codec copy)."""
    ffmpeg = _which_ffmpeg()
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".txt",
        delete=False,
        encoding="utf-8",
    ) as tf:
        list_path = Path(tf.name)
        for p in segment_paths:
            # concat demuxer requires escaped paths
            safe = p.as_posix().replace("'", "'\\''")
            tf.write(f"file '{safe}'\n")

    try:
        cmd = [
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
            output_mp4.as_posix(),
        ]
        _run(cmd)
    finally:
        list_path.unlink(missing_ok=True)


def build_video(
    image_paths: list[Path],
    audio_paths: list[Path],
    output_mp4: Path,
    work_dir: Path,
) -> None:
    segs = segments_to_mp4(image_paths, audio_paths, work_dir / "segments")
    concat_segments(segs, output_mp4)
