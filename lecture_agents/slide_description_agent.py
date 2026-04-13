"""Slide description agent: rasterize PDF, then describe each slide with cumulative context."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from lecture_agents.config import gemini_model
from lecture_agents.extract import pdf_to_images
from lecture_agents.gemini_rest import generate_text_with_image
from lecture_agents.repo_root import repo_root


def new_project_dir(base: Path | None = None) -> Path:
    """projects/project_<YYYY-MM-DD_HH-MM-SS> under repo root."""
    root = base or repo_root()
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    path = root / "projects" / f"project_{stamp}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _describe_one_slide(
    slide_index: int,
    total: int,
    image_path: Path,
    previous_descriptions: list[str],
) -> str:
    prev_block = ""
    if previous_descriptions:
        lines = [f"Slide {j}: {text}" for j, text in enumerate(previous_descriptions, start=1)]
        prev_block = (
            "Previous slide descriptions (for narrative continuity; do not copy them):\n"
            + "\n".join(lines)
            + "\n\n"
        )
    prompt = (
        f"{prev_block}"
        f"You are describing a lecture slide for a narrator who cannot see it.\n\n"
        f"This is slide {slide_index} of {total}.\n\n"
        "Describe ONLY this slide's visible content: title, bullet points, diagrams, equations, "
        "and any on-slide text you can read. If relevant, briefly note how it connects to earlier "
        "slides. Use 2–6 clear sentences. Do not invent content that is not visible."
    )
    return generate_text_with_image(prompt, image_path)


def run_slide_description_pipeline(
    pdf_path: Path,
    project_dir: Path | None = None,
    pdf_zoom: float = 2.0,
) -> tuple[Path, list[dict]]:
    """
    Rasterize PDF to project_dir/slide_images/, then build cumulative descriptions.
    Returns (project_dir, slides_payload for JSON).
    """
    pdf_path = pdf_path.resolve()
    if not pdf_path.is_file():
        raise FileNotFoundError(pdf_path)

    proj = project_dir or new_project_dir()
    proj.mkdir(parents=True, exist_ok=True)
    slide_dir = proj / "slide_images"
    image_paths = pdf_to_images(pdf_path, slide_dir, zoom=pdf_zoom)

    descriptions_so_far: list[str] = []
    slides_out: list[dict] = []

    for i, img_path in enumerate(image_paths, start=1):
        desc = _describe_one_slide(
            i,
            len(image_paths),
            img_path,
            descriptions_so_far,
        )
        descriptions_so_far.append(desc)
        slides_out.append(
            {
                "slide": i,
                "image": img_path.name,
                "description": desc,
            }
        )

    return proj, slides_out


def write_slide_description_json(
    project_dir: Path,
    source_pdf: Path,
    slides: list[dict],
) -> Path:
    out = project_dir / "slide_description.json"
    payload = {
        "project_dir": project_dir.name,
        "source_pdf": str(source_pdf.resolve()),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": gemini_model(),
        "slide_count": len(slides),
        "slides": slides,
    }
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out
