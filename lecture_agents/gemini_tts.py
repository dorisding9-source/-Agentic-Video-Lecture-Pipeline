"""Gemini text-to-speech via generateContent (REST), PCM → WAV."""

from __future__ import annotations

import base64
import json
import ssl
import urllib.error
import urllib.request
import wave
from pathlib import Path

try:
    import certifi
except ImportError:
    certifi = None  # type: ignore[assignment]

from lecture_agents.config import gemini_api_key, gemini_tts_model, gemini_tts_voice


def _ssl_context() -> ssl.SSLContext:
    if certifi is not None:
        return ssl.create_default_context(cafile=certifi.where())
    return ssl.create_default_context()


def synthesize_gemini_chunk_to_wav(
    text: str,
    out_wav: Path,
    *,
    voice_name: str | None = None,
    model: str | None = None,
) -> None:
    """
    One TTS request; writes 24 kHz mono s16le WAV (from model PCM inline data).
    """
    key = gemini_api_key()
    m = (model or gemini_tts_model()).strip()
    model_id = m if m.startswith("models/") else f"models/{m}"
    voice = (voice_name or gemini_tts_voice()).strip()

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/"
        f"{model_id}:generateContent?key={key}"
    )
    body = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": text.strip()}],
            }
        ],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": voice,
                    }
                }
            },
        },
    }
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=300, context=_ssl_context()) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini TTS HTTP {e.code}: {err_body}") from e

    candidates = payload.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"No candidates in Gemini TTS response: {payload}")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    if not parts:
        raise RuntimeError(f"No parts in Gemini TTS response: {payload}")
    part0 = parts[0]
    inline = part0.get("inline_data") or part0.get("inlineData")
    if not inline:
        raise RuntimeError(f"No inline audio in Gemini TTS response: {payload}")
    b64 = inline.get("data") or ""
    if not b64:
        raise RuntimeError("Empty audio data from Gemini TTS.")
    pcm = base64.standard_b64decode(b64)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(out_wav.as_posix(), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm)
