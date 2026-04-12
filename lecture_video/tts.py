"""Text-to-speech via Microsoft Edge neural voices (edge-tts)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import edge_tts


async def _synthesize_one(text: str, voice: str, out_path: Path) -> None:
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(out_path.as_posix())


def synthesize_slides(
    narrations: list[str],
    audio_dir: Path,
    voice: str = "en-US-GuyNeural",
) -> list[Path]:
    """
    Write one audio file per slide. Returns paths in slide order.
    """
    audio_dir.mkdir(parents=True, exist_ok=True)
    paths = [audio_dir / f"slide_{i + 1:04d}.mp3" for i in range(len(narrations))]

    async def _run() -> None:
        await asyncio.gather(
            *[
                _synthesize_one(text, voice, paths[i])
                for i, text in enumerate(narrations)
            ]
        )

    asyncio.run(_run())
    return paths
