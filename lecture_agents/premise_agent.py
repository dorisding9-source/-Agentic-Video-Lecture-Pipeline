"""Premise agent: slide_description.json → structured premise.json via Gemini."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from lecture_agents.config import gemini_model
from lecture_agents.gemini_rest import generate_text
from lecture_agents.jsonutil import parse_json_blob


PREMISE_PROMPT = """You are summarizing a lecture from per-slide text descriptions (a narrator could not see the slides).

Read the JSON below. It has a "slides" array; each item has "slide", "image", and "description".

Return ONLY valid JSON (no markdown) with exactly these keys:
{
  "thesis": "One or two sentences: the central claim or purpose of the lecture.",
  "scope": "What the session covers and what it deliberately excludes or only touches lightly.",
  "learning_objectives": ["3-7 concrete objectives starting with verbs, e.g. explain, build, compare"],
  "audience": "Who this is for (background, role, prerequisites implied by the deck).",
  "key_themes": ["3-8 short phrases naming recurring ideas, tools, or motifs"],
  "structure_summary": "One short paragraph on how the narrative / arc of the deck unfolds across slides."
}

Be faithful to the slide descriptions; do not invent institutions, assignments, or facts not supported by the text.

Input JSON:
"""


def load_slide_descriptions(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "slides" not in data:
        raise ValueError("slide_description.json must be an object with a 'slides' array.")
    return data


def build_premise_from_slide_descriptions(slide_description_path: Path) -> dict:
    """Call Gemini; return premise fields plus meta."""
    bundle = load_slide_descriptions(slide_description_path)
    clipped = json.dumps(bundle, ensure_ascii=False, indent=2)
    if len(clipped) > 100_000:
        clipped = clipped[:100_000] + "\n…[truncated]"

    raw = generate_text(
        PREMISE_PROMPT + clipped,
        response_mime_type="application/json",
    )
    premise = parse_json_blob(raw)
    if not isinstance(premise, dict):
        raise ValueError("Premise model output must be a JSON object.")

    required = (
        "thesis",
        "scope",
        "learning_objectives",
        "audience",
        "key_themes",
        "structure_summary",
    )
    missing = [k for k in required if k not in premise]
    if missing:
        raise ValueError(f"premise.json missing keys: {missing}")
    if not isinstance(premise.get("learning_objectives"), list):
        raise ValueError("learning_objectives must be an array.")
    if not isinstance(premise.get("key_themes"), list):
        raise ValueError("key_themes must be an array.")

    premise.pop("meta", None)
    out = dict(premise)
    out["meta"] = {
        "source_slide_description": str(slide_description_path.resolve()),
        "source_slide_count": len(bundle.get("slides") or []),
        "source_pdf": bundle.get("source_pdf"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": gemini_model(),
    }
    return out


def write_premise_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
