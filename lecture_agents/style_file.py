"""Build `style.json`: structured instructor speaking style from a lecture transcript."""

from __future__ import annotations

import json
from pathlib import Path

import google.generativeai as genai

from lecture_agents.config import gemini_api_key, gemini_model
from lecture_agents.jsonutil import parse_json_blob


STYLE_JSON_PROMPT = """You are analyzing a raw lecture transcript (live class / stream).
Infer how this instructor speaks so a *different* narration can match their style (not copy their words).

Return ONLY valid JSON with exactly these keys (strings unless noted):

- "tone": overall voice (e.g. casual-professional, playful, direct)
- "register": one of "formal", "neutral", "conversational"
- "pacing": one of "slow", "medium", "fast" (spoken rhythm, tangents included)
- "fillers": how often and which kinds ("um", "uh", "like", "you know") — describe pattern, not a count
- "framing": how they set up ideas (stories first, problem/solution, rhetorical questions, "heads up", disclaimers)
- "audience_address": how they talk *to* listeners (chat, "bro", inclusive jokes, reassurance, polls)
- "humor": one of "none", "light", "frequent" plus a short note on what kind
- "signposting": one of "heavy", "moderate", "light" (explicit section cues, "okay so", "alright")
- "sentence_length": one of "short", "mixed", "long"
- "emphasis_patterns": what they stress (lists, contrasts, warnings, homework logistics, "cool/awesome")
- "lexical_notes": recurring words, internet/slang, self-correction, hedging ("I don't know", "maybe")
- "example_phrases": array of 4-6 short snippets (under 12 words each) that capture voice — not long quotes
- "notes_for_narrator": 2-4 sentences: concrete guidance for TTS or a human narrator to sound like this instructor

Transcript:
"""


def _generate(text: str) -> str:
    genai.configure(api_key=gemini_api_key())
    model = genai.GenerativeModel(gemini_model())
    resp = model.generate_content(text)
    if not resp.text:
        raise RuntimeError("Empty response from Gemini when building style.json.")
    return resp.text


def build_style_document(transcript: str) -> dict:
    """Call Gemini to produce the structured style object."""
    clipped = transcript[:120_000]
    raw = _generate(STYLE_JSON_PROMPT + clipped)
    data = parse_json_blob(raw)
    if not isinstance(data, dict):
        raise ValueError("style.json: expected a JSON object at top level.")
    required = (
        "tone",
        "register",
        "pacing",
        "fillers",
        "framing",
        "audience_address",
        "humor",
        "signposting",
        "sentence_length",
        "emphasis_patterns",
        "lexical_notes",
        "example_phrases",
        "notes_for_narrator",
    )
    missing = [k for k in required if k not in data]
    if missing:
        raise ValueError(f"style.json: missing keys: {missing}")
    if not isinstance(data.get("example_phrases"), list):
        raise ValueError("style.json: example_phrases must be an array.")
    return data


def write_style_json(out_path: Path, data: dict) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_style_json(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("style.json must contain a JSON object.")
    return data
