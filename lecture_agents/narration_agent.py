"""Narration agent: per-slide vision + style, premise, arc, descriptions, prior narrations → spoken lines."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from lecture_agents.config import gemini_model
from lecture_agents.gemini_rest import generate_text_with_image
from lecture_agents.repo_root import repo_root


def _strip_meta(obj: dict) -> dict:
    return {k: v for k, v in obj.items() if k != "meta"}


def _load_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return data


def _prior_narrations_block(prior: list[dict]) -> str:
    if not prior:
        return "(No prior slides yet — this is the opening.)"
    lines = []
    for p in prior:
        lines.append(f"Slide {p['slide']}:\n{p['narration']}")
    return "\n\n".join(lines)


def build_slide_narration_prompt(
    *,
    slide_number: int,
    slide_index: int,
    total_slides: int,
    is_title_slide: bool,
    style: dict,
    premise: dict,
    arc: dict,
    slide_description_document: dict,
    prior_narrations: list[dict],
) -> str:
    """Assemble the user prompt for one slide (text only; image sent separately)."""
    desc_json = json.dumps(slide_description_document, ensure_ascii=False, indent=2)
    if len(desc_json) > 120_000:
        desc_json = desc_json[:120_000] + "\n…[truncated]"

    style_json = json.dumps(style, ensure_ascii=False, indent=2)
    premise_json = json.dumps(premise, ensure_ascii=False, indent=2)
    arc_json = json.dumps(arc, ensure_ascii=False, indent=2)

    title_rule = ""
    if is_title_slide:
        title_rule = """
TITLE SLIDE (slide 1): This segment must:
- Introduce the speaker in first person (e.g. "Hi, I'm…" or "Welcome — I'm your instructor for this session"). Do not invent a full name if none appears in the materials; you may use a short role-based intro.
- Give a concise summary of what this lecture topic is about and why it matters, aligned with the premise thesis.
Keep it welcoming and natural; roughly 40–90 spoken words unless the style notes call for shorter bursts.
"""

    return f"""You are writing ONE continuous voiceover segment for a lecture video. You see the current slide image attached.

Match the speaking style in STYLE_JSON (tone, register, pacing, signposting, notes_for_narrator). Do not copy example_phrases verbatim; capture the voice.

Use PREMISE_JSON and ARC_JSON for thematic consistency: what the deck argues and how this slide fits the flow.

The full per-slide visual descriptions are in SLIDE_DESCRIPTION_JSON (for context). The current slide is {slide_index} of {total_slides} (slide number {slide_number} in the deck).

PRIOR NARRATIONS (do not repeat them; continue naturally from where the last segment ended):
{_prior_narrations_block(prior_narrations)}
{title_rule}
RULES FOR THIS SEGMENT (slide {slide_index} of {total_slides}):
- Spoken English only: clear sentences for TTS. No markdown, no bullet labels, no "Slide 3:" prefix.
- Length: about 35–100 spoken words unless this is a minimal transition slide (then shorter is fine).
- Stay faithful to what is visible and described for this slide; do not invent assignments, URLs, or institutional details not supported by the materials.
- Connect smoothly from prior narrations without redundant recap unless the arc suggests a brief pivot.

STYLE_JSON:
{style_json}

PREMISE_JSON:
{premise_json}

ARC_JSON:
{arc_json}

SLIDE_DESCRIPTION_JSON:
{desc_json}

Write only the narration text for slide {slide_index} (slide number {slide_number}). No other text.
"""


def run_narration_pipeline(
    *,
    project_dir: Path,
    style_path: Path,
    premise_path: Path,
    arc_path: Path,
    slide_description_path: Path,
) -> dict:
    """Generate per-slide narrations; return document for slide_description_narration.json."""
    project_dir = project_dir.resolve()
    slide_description_path = slide_description_path.resolve()
    style_path = style_path.resolve()
    premise_path = premise_path.resolve()
    arc_path = arc_path.resolve()

    style = _load_json(style_path)
    premise = _strip_meta(_load_json(premise_path))
    arc = _strip_meta(_load_json(arc_path))
    bundle = _load_json(slide_description_path)
    slides = bundle.get("slides")
    if not isinstance(slides, list) or not slides:
        raise ValueError("slide_description.json must contain a non-empty slides array.")

    slide_dir = project_dir / "slide_images"
    if not slide_dir.is_dir():
        raise FileNotFoundError(f"Slide images folder not found: {slide_dir}")

    prior: list[dict] = []
    out_slides: list[dict] = []

    total = len(slides)
    for i, item in enumerate(slides, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"slides[{i - 1}] must be an object.")
        num = int(item.get("slide", i))
        image_name = item.get("image", "")
        description = item.get("description", "")
        img_path = slide_dir / image_name
        if not img_path.is_file():
            raise FileNotFoundError(f"Missing slide image: {img_path}")

        is_title = num == 1
        prompt = build_slide_narration_prompt(
            slide_number=num,
            slide_index=i,
            total_slides=total,
            is_title_slide=is_title,
            style=style,
            premise=premise,
            arc=arc,
            slide_description_document=bundle,
            prior_narrations=prior,
        )
        narration = generate_text_with_image(prompt, img_path).strip()
        prior.append({"slide": num, "narration": narration})
        out_slides.append(
            {
                "slide": num,
                "image": image_name,
                "description": description,
                "narration": narration,
            }
        )

    return {
        "project_dir": bundle.get("project_dir", project_dir.name),
        "source_pdf": bundle.get("source_pdf"),
        "slide_description_source": str(slide_description_path),
        "style_source": str(style_path),
        "premise_source": str(premise_path),
        "arc_source": str(arc_path),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": gemini_model(),
        "slide_count": len(out_slides),
        "slides": out_slides,
    }


def write_slide_description_narration_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def default_style_path() -> Path:
    """Root `style.json` next to the `lecture_agents` package."""
    return repo_root() / "style.json"
