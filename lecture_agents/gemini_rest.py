"""Call Gemini generateContent over HTTPS (no google-generativeai / PIL required)."""

from __future__ import annotations

import json
import base64
import ssl
import urllib.error
import urllib.request
from pathlib import Path

try:
    import certifi
except ImportError:
    certifi = None  # type: ignore[assignment]

from lecture_agents.config import gemini_api_key, gemini_model


def _ssl_context() -> ssl.SSLContext:
    """macOS Python.org builds often lack a default CA bundle; certifi fixes HTTPS."""
    if certifi is not None:
        return ssl.create_default_context(cafile=certifi.where())
    return ssl.create_default_context()


def generate_text_with_image(prompt: str, image_png_path: Path) -> str:
    """Send one text part + one inline PNG to Gemini; return assistant text."""
    key = gemini_api_key()
    model = gemini_model().strip()
    model_id = model if model.startswith("models/") else f"models/{model}"

    b64 = base64.standard_b64encode(image_png_path.read_bytes()).decode("ascii")
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/"
        f"{model_id}:generateContent?key={key}"
    )
    body = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": "image/png",
                            "data": b64,
                        }
                    },
                ],
            }
        ]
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
        raise RuntimeError(f"Gemini HTTP {e.code}: {err_body}") from e

    candidates = payload.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"No candidates in Gemini response: {payload}")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    texts = [p.get("text", "") for p in parts if p.get("text")]
    if not texts:
        raise RuntimeError(f"Empty text in Gemini response: {payload}")
    return "\n".join(texts).strip()


def generate_text(
    prompt: str,
    *,
    response_mime_type: str | None = None,
) -> str:
    """Text-only generateContent; optional JSON MIME type for structured outputs."""
    key = gemini_api_key()
    model = gemini_model().strip()
    model_id = model if model.startswith("models/") else f"models/{model}"
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/"
        f"{model_id}:generateContent?key={key}"
    )
    body: dict = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": prompt}],
            }
        ],
    }
    if response_mime_type:
        body["generationConfig"] = {"responseMimeType": response_mime_type}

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
        raise RuntimeError(f"Gemini HTTP {e.code}: {err_body}") from e

    candidates = payload.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"No candidates in Gemini response: {payload}")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    texts = [p.get("text", "") for p in parts if p.get("text")]
    if not texts:
        raise RuntimeError(f"Empty text in Gemini response: {payload}")
    return "\n".join(texts).strip()
