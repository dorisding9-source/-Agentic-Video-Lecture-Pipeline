"""Per-slide MP3 from narrations (Edge, Gemini TTS, ElevenLabs) with chunk merge."""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import ssl
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

try:
    import certifi
except ImportError:
    certifi = None  # type: ignore[assignment]

from lecture_agents.audio_merge import concat_audio_files, wav_to_mp3
from lecture_agents.config import (
    elevenlabs_api_key,
    elevenlabs_voice_id,
    gemini_tts_model,
    gemini_tts_voice,
)
from lecture_agents.gemini_tts import synthesize_gemini_chunk_to_wav


def _ssl_context() -> ssl.SSLContext:
    if certifi is not None:
        return ssl.create_default_context(cafile=certifi.where())
    return ssl.create_default_context()


# Conservative limits to avoid provider timeouts or request caps.
MAX_CHARS_EDGE = 2800
MAX_CHARS_GEMINI = 2000
MAX_CHARS_ELEVEN = 4500


def chunk_narration(text: str, max_chars: int) -> list[str]:
    """Split at sentence boundaries; hard-split oversized pieces."""
    text = (text or "").strip()
    if not text:
        return [""]
    if len(text) <= max_chars:
        return [text]

    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks: list[str] = []
    buf: list[str] = []
    buf_len = 0

    def flush() -> None:
        nonlocal buf, buf_len
        if buf:
            chunks.append(" ".join(buf))
            buf = []
            buf_len = 0

    for s in sentences:
        s = s.strip()
        if not s:
            continue
        if len(s) > max_chars:
            flush()
            for k in range(0, len(s), max_chars):
                chunks.append(s[k : k + max_chars])
            continue
        need = len(s) + (1 if buf else 0)
        if buf_len + need <= max_chars:
            buf.append(s)
            buf_len += need
        else:
            flush()
            buf = [s]
            buf_len = len(s)
    flush()
    return chunks if chunks else [text[:max_chars]]


async def _edge_save(text: str, path: Path, voice: str) -> None:
    try:
        import edge_tts
    except ImportError as e:
        raise RuntimeError(
            "The edge TTS provider requires the edge-tts package. "
            "Install with: pip install edge-tts"
        ) from e
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(path.as_posix())


async def _synthesize_edge_async(text: str, out_mp3: Path, voice: str) -> None:
    chunks = chunk_narration(text, MAX_CHARS_EDGE)
    if len(chunks) == 1:
        await _edge_save(chunks[0], out_mp3, voice)
        return
    tmp = tempfile.mkdtemp(prefix="edge_tts_")
    try:
        parts: list[Path] = []
        for i, ch in enumerate(chunks):
            p = Path(tmp) / f"part_{i:03d}.mp3"
            await _edge_save(ch, p, voice)
            parts.append(p)
        concat_audio_files(parts, out_mp3)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def synthesize_edge_to_mp3(text: str, out_mp3: Path, voice: str = "en-US-GuyNeural") -> None:
    asyncio.run(_synthesize_edge_async(text, out_mp3, voice))


def synthesize_gemini_to_mp3(
    text: str,
    out_mp3: Path,
    *,
    voice: str | None = None,
    model: str | None = None,
) -> None:
    chunks = chunk_narration(text, MAX_CHARS_GEMINI)
    tmp = tempfile.mkdtemp(prefix="gemini_tts_")
    try:
        wavs: list[Path] = []
        v = voice or gemini_tts_voice()
        m = model or gemini_tts_model()
        for i, ch in enumerate(chunks):
            w = Path(tmp) / f"part_{i:03d}.wav"
            synthesize_gemini_chunk_to_wav(ch, w, voice_name=v, model=m)
            wavs.append(w)
        merged = Path(tmp) / "merged.wav"
        if len(wavs) == 1:
            wav_to_mp3(wavs[0], out_mp3)
        else:
            concat_audio_files(wavs, merged)
            wav_to_mp3(merged, out_mp3)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _elevenlabs_one(text: str, out_path: Path, *, voice_id: str, api_key: str) -> None:
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    body = json.dumps(
        {
            "text": text,
            "model_id": "eleven_multilingual_v2",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=300, context=_ssl_context()) as resp:
            out_path.write_bytes(resp.read())
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"ElevenLabs HTTP {e.code}: {err}") from e


def synthesize_elevenlabs_to_mp3(
    text: str,
    out_mp3: Path,
    *,
    voice_id: str | None = None,
    api_key: str | None = None,
) -> None:
    key = api_key or elevenlabs_api_key()
    if not key:
        raise RuntimeError(
            "Set ELEVENLABS_API_KEY in .env for ElevenLabs TTS."
        )
    vid = voice_id or elevenlabs_voice_id()
    chunks = chunk_narration(text, MAX_CHARS_ELEVEN)
    if len(chunks) == 1:
        _elevenlabs_one(chunks[0], out_mp3, voice_id=vid, api_key=key)
        return
    tmp = tempfile.mkdtemp(prefix="eleven_tts_")
    try:
        parts: list[Path] = []
        for i, ch in enumerate(chunks):
            p = Path(tmp) / f"part_{i:03d}.mp3"
            _elevenlabs_one(ch, p, voice_id=vid, api_key=key)
            parts.append(p)
        concat_audio_files(parts, out_mp3)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def load_narration_slides(narration_json: Path) -> list[dict]:
    data = json.loads(narration_json.read_text(encoding="utf-8"))
    slides = data.get("slides")
    if not isinstance(slides, list) or not slides:
        raise ValueError("slide_description_narration.json must contain a non-empty slides array.")
    return slides


def slide_audio_filename(slide_entry: dict, fallback_index: int) -> str:
    num = slide_entry.get("slide")
    if isinstance(num, int):
        n = num
    else:
        try:
            n = int(num)
        except (TypeError, ValueError):
            n = fallback_index
    return f"slide_{n:03d}.mp3"


def synthesize_project_audio(
    project_dir: Path,
    narration_json: Path,
    *,
    provider: str = "edge",
    edge_voice: str = "en-US-GuyNeural",
    gemini_voice: str | None = None,
    gemini_tts_model_override: str | None = None,
    elevenlabs_voice: str | None = None,
) -> list[Path]:
    """
    Write project_dir/audio/slide_XXX.mp3 for each slide. Provider: edge | gemini | elevenlabs.
    """
    project_dir = project_dir.resolve()
    narration_json = narration_json.resolve()
    slides = load_narration_slides(narration_json)

    audio_dir = project_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    out_paths: list[Path] = []

    for i, entry in enumerate(slides, start=1):
        text = (entry.get("narration") or "").strip()
        if not text:
            text = " "  # avoid empty TTS requests
        name = slide_audio_filename(entry, i)
        out_mp3 = audio_dir / name

        if provider == "edge":
            synthesize_edge_to_mp3(text, out_mp3, voice=edge_voice)
        elif provider == "gemini":
            synthesize_gemini_to_mp3(
                text,
                out_mp3,
                voice=gemini_voice,
                model=gemini_tts_model_override,
            )
        elif provider == "elevenlabs":
            synthesize_elevenlabs_to_mp3(
                text,
                out_mp3,
                voice_id=elevenlabs_voice,
            )
        else:
            raise ValueError(f"Unknown TTS provider: {provider}")

        out_paths.append(out_mp3)

    return out_paths
