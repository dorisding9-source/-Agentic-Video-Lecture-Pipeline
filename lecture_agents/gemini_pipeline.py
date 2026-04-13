"""Multi-stage Gemini agents: style, slide descriptions, premise/arc, narration."""

from __future__ import annotations

import json
from pathlib import Path

import google.generativeai as genai
from PIL import Image

from lecture_agents.config import gemini_api_key, gemini_model
from lecture_agents.jsonutil import parse_json_blob
from lecture_agents.style_file import build_style_document


def _client():
    genai.configure(api_key=gemini_api_key())
    return genai.GenerativeModel(gemini_model())


def _generate(prompt: str, images: list[Image.Image] | None = None) -> str:
    model = _client()
    parts: list = [prompt]
    if images:
        parts.extend(images)
    resp = model.generate_content(parts)
    if not resp.text:
        raise RuntimeError("Empty response from Gemini.")
    return resp.text


def style_profile_from_transcript(transcript: str) -> dict:
    """Same schema as root `style.json` (see `lecture_agents.style_file`)."""
    return build_style_document(transcript)


def describe_slides(image_paths: list[Path]) -> list[str]:
    """One visual description per slide image (multimodal)."""
    descriptions: list[str] = []
    template = """Describe this lecture slide for a narrator who cannot see it.
Focus on: title, main claim, bullets, diagrams/axes labels, equations if any.
2-4 sentences, neutral and precise. Do not invent content you cannot read."""
    for idx, p in enumerate(image_paths, start=1):
        img = Image.open(p).convert("RGB")
        text = _generate(
            f"Slide {idx} of {len(image_paths)}.\n{template}",
            images=[img],
        )
        descriptions.append(text.strip())
    return descriptions


def premise_and_arc(style: dict, slide_descriptions: list[str]) -> dict:
    """High-level premise and narrative arc across the deck."""
    payload = {
        "style_profile": style,
        "slide_descriptions": slide_descriptions,
    }
    prompt = """You are planning a single continuous voiceover for a lecture video.

Given the style profile and per-slide visual descriptions, produce:
1) premise — what this deck is teaching and why it matters (2-4 sentences)
2) arc — how the story should unfold across slides (one paragraph)
3) slide_roles — one line per slide: how this slide advances the arc (same order as input)

Return ONLY valid JSON:
{
  "premise": "...",
  "arc": "...",
  "slide_roles": ["...", "..."]
}

Input JSON:
"""
    text = _generate(prompt + json.dumps(payload, ensure_ascii=False))
    data = parse_json_blob(text)
    if not isinstance(data, dict):
        raise ValueError("premise/arc: expected JSON object")
    roles = data.get("slide_roles") or []
    if len(roles) != len(slide_descriptions):
        raise ValueError(
            f"slide_roles length {len(roles)} != slides {len(slide_descriptions)}"
        )
    return data


def narrations_per_slide(
    style: dict,
    premise_arc: dict,
    slide_descriptions: list[str],
) -> list[str]:
    """Spoken narration per slide, matching inferred speaking style."""
    bundle = {
        "style_profile": style,
        "premise": premise_arc.get("premise", ""),
        "arc": premise_arc.get("arc", ""),
        "slide_roles": premise_arc.get("slide_roles", []),
        "slide_descriptions": slide_descriptions,
    }
    prompt = """Write spoken narration for each slide of a lecture video.

Rules:
- Output exactly one string per slide, same order as slide_descriptions.
- Match register, pace, signposting, and tone implied by style_profile (do not mimic verbatim transcript).
- Each segment should be self-contained for audio: clear spoken sentences, no markdown.
- Length: roughly 25-90 spoken words per slide unless the slide is a title-only transition (then shorter).
- Smoothly connect to the narrative arc: use slide_roles as guidance.
- If a slide is dense, prioritize the main idea listeners need.

Return ONLY valid JSON:
{ "narrations": ["...", "..."] }

Input JSON:
"""
    text = _generate(prompt + json.dumps(bundle, ensure_ascii=False))
    data = parse_json_blob(text)
    if not isinstance(data, dict) or "narrations" not in data:
        raise ValueError("narrations: expected object with narrations array")
    narrations = data["narrations"]
    if len(narrations) != len(slide_descriptions):
        raise ValueError(
            f"narrations length {len(narrations)} != slides {len(slide_descriptions)}"
        )
    return [str(s).strip() for s in narrations]
