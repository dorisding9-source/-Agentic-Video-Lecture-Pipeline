"""Arc agent: premise.json + slide_description.json → structured arc.json via Gemini."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from lecture_agents.config import gemini_model
from lecture_agents.gemini_rest import generate_text
from lecture_agents.jsonutil import parse_json_blob


ARC_PROMPT = """You are designing the narrative arc of a lecture for a narrator who only has text (not the slides).

You receive two JSON inputs:
1) PREMISE — thesis, scope, learning objectives, audience, key themes, structure_summary (may include a "meta" block; ignore meta for reasoning).
2) SLIDE_DESCRIPTION — project metadata and a "slides" array; each item has "slide" (number), "image", and "description".

Task: describe how the lecture unfolds as a coherent arc that is **consistent with the premise** (thesis and scope) and **faithful to the slide order and descriptions**. Do not invent assignments, institutions, or facts not supported by the slide text.

Return ONLY valid JSON (no markdown) with exactly these keys:
{
  "arc_summary": "Two or three sentences: the overall narrative spine of the session.",
  "flow": "One paragraph: how the session moves (e.g. hook → problem → framework → examples → synthesis → outlook), in order.",
  "phases": [
    {
      "label": "Short name for this phase or act (e.g. Motivation, Deep dive, Wrap-up).",
      "order": 1,
      "slide_span": [1, 5],
      "goal": "What this segment aims to establish or accomplish.",
      "how_it_builds": "How it extends or sharpens what came before (empty string if first phase)."
    }
  ],
  "idea_progression": "One paragraph: how ideas accumulate, recur, and pay off across slides.",
  "premise_alignment": "One paragraph: explicitly tie this arc to the premise thesis and scope; note any narrowing or emphasis."
}

Rules for "phases":
- Cover the full slide deck without large gaps; slide_span is inclusive [first_slide, last_slide], integers.
- Use 3–7 phases unless the deck is tiny (then fewer).
- "order" is 1-based sequence.

--- PREMISE JSON ---
"""

ARC_PROMPT_PART2 = """

--- SLIDE_DESCRIPTION JSON ---
"""


def _load_premise_for_prompt(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("premise.json must be a JSON object.")
    core = {k: v for k, v in data.items() if k != "meta"}
    needed = ("thesis", "scope", "learning_objectives", "audience", "key_themes", "structure_summary")
    missing = [k for k in needed if k not in core]
    if missing:
        raise ValueError(f"premise.json missing keys needed for arc: {missing}")
    return core


def load_slide_descriptions(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "slides" not in data:
        raise ValueError("slide_description.json must be an object with a 'slides' array.")
    return data


def build_arc_from_premise_and_slides(
    premise_path: Path,
    slide_description_path: Path,
) -> dict:
    premise_core = _load_premise_for_prompt(premise_path)
    slides_bundle = load_slide_descriptions(slide_description_path)

    p_json = json.dumps(premise_core, ensure_ascii=False, indent=2)
    s_json = json.dumps(slides_bundle, ensure_ascii=False, indent=2)
    if len(p_json) > 40_000:
        p_json = p_json[:40_000] + "\n…[truncated]"
    if len(s_json) > 100_000:
        s_json = s_json[:100_000] + "\n…[truncated]"

    raw = generate_text(
        ARC_PROMPT + p_json + ARC_PROMPT_PART2 + s_json,
        response_mime_type="application/json",
    )
    arc = parse_json_blob(raw)
    if not isinstance(arc, dict):
        raise ValueError("Arc model output must be a JSON object.")

    required = (
        "arc_summary",
        "flow",
        "phases",
        "idea_progression",
        "premise_alignment",
    )
    missing = [k for k in required if k not in arc]
    if missing:
        raise ValueError(f"arc.json missing keys: {missing}")
    if not isinstance(arc.get("phases"), list) or not arc["phases"]:
        raise ValueError("phases must be a non-empty array.")

    for i, ph in enumerate(arc["phases"]):
        if not isinstance(ph, dict):
            raise ValueError(f"phases[{i}] must be an object.")
        for key in ("label", "order", "slide_span", "goal", "how_it_builds"):
            if key not in ph:
                raise ValueError(f"phases[{i}] missing key: {key}")
        span = ph["slide_span"]
        if (
            not isinstance(span, list)
            or len(span) != 2
            or not all(isinstance(x, int) for x in span)
        ):
            raise ValueError(f"phases[{i}].slide_span must be [int, int].")

    arc.pop("meta", None)
    out = dict(arc)
    out["meta"] = {
        "source_premise": str(premise_path.resolve()),
        "source_slide_description": str(slide_description_path.resolve()),
        "source_slide_count": len(slides_bundle.get("slides") or []),
        "source_pdf": slides_bundle.get("source_pdf"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": gemini_model(),
    }
    return out


def write_arc_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
