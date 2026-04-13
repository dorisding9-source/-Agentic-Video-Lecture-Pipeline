"""Assemble project slide_images/*.png + audio/slide_XXX.mp3 → one MP4 (PDF basename)."""

from __future__ import annotations

import json
from pathlib import Path

from lecture_agents.assemble import build_video


def load_slide_manifest(project_dir: Path, slide_json: Path) -> dict:
    data = json.loads(slide_json.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "slides" not in data:
        raise ValueError(f"Expected object with slides: {slide_json}")
    return data


def resolve_image_audio_pairs(project_dir: Path, slide_json: Path) -> tuple[list[Path], list[Path]]:
    """
    Align slide_images/<image> with audio/slide_XXX.mp3 using slide order and slide numbers
    from slide_description.json or slide_description_narration.json.
    """
    project_dir = project_dir.resolve()
    slide_json = slide_json.resolve()
    data = load_slide_manifest(project_dir, slide_json)
    slides = data.get("slides") or []
    if not isinstance(slides, list) or not slides:
        raise ValueError("slides must be a non-empty array.")

    img_dir = project_dir / "slide_images"
    aud_dir = project_dir / "audio"
    images: list[Path] = []
    audios: list[Path] = []

    for i, entry in enumerate(slides, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"slides[{i - 1}] must be an object.")
        image_name = entry.get("image", "")
        if not image_name:
            raise ValueError(f"slides[{i - 1}] missing image filename.")

        sn = entry.get("slide", i)
        try:
            slide_num = int(sn)
        except (TypeError, ValueError):
            slide_num = i

        img_path = img_dir / image_name
        aud_path = aud_dir / f"slide_{slide_num:03d}.mp3"

        if not img_path.is_file():
            raise FileNotFoundError(f"Missing slide image: {img_path}")
        if not aud_path.is_file():
            raise FileNotFoundError(f"Missing audio: {aud_path}")

        images.append(img_path)
        audios.append(aud_path)

    return images, audios


def default_output_mp4(project_dir: Path, slide_json: Path) -> Path:
    """`<PDF stem>.mp4` in the project folder when source_pdf is set; else `<project_dir name>.mp4`."""
    data = load_slide_manifest(project_dir, slide_json)
    pdf = data.get("source_pdf")
    if isinstance(pdf, str) and pdf.strip():
        stem = Path(pdf.strip()).stem
        if stem:
            return project_dir.resolve() / f"{stem}.mp4"
    return project_dir.resolve() / f"{project_dir.resolve().name}.mp4"


def assemble_project_video(
    project_dir: Path,
    slide_json: Path,
    output_mp4: Path | None = None,
) -> Path:
    """
    Mux each still PNG with matching MP3 (duration follows audio via ffmpeg -shortest),
    then concat to one MP4. Work files under project_dir/video_work/.
    """
    project_dir = project_dir.resolve()
    slide_json = slide_json.resolve()
    out = output_mp4.resolve() if output_mp4 else default_output_mp4(project_dir, slide_json)

    images, audios = resolve_image_audio_pairs(project_dir, slide_json)
    work = project_dir / "video_work"
    build_video(images, audios, out, work)
    return out
